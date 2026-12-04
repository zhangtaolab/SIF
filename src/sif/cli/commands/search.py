"""Search commands."""

from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape, quoteattr

import click
from pydantic import ValidationError
from rich.cells import cell_len
from rich.console import Console, ConsoleOptions, RenderResult
from rich.markup import escape
from rich.measure import Measurement
from rich.table import Table
from rich.text import Text

from sif.cli.error_handling import open_initialized_database, sqlite_vec_remedy
from sif.cli.filter_options import parse_filter_option
from sif.cli.formatters import add_line_numbers_to_results, prepend_line_numbers
from sif.config.settings import get_settings
from sif.core.filters import FilterNode
from sif.core.models import Collection, QueryLogEntry, SearchOptions, SearchResult, SearchType
from sif.database.database import Database
from sif.database.repositories import CollectionRepository, QueryLogRepository
from sif.embedding.identity import (
    EmbedderIdentity,
    IdentityCheck,
    IdentityDimensionError,
    check_identity,
    schema_embedding_dim,
    warn_identity_mismatch_once,
)
from sif.indexing.drift import detect_drift, refresh_drifted
from sif.indexing.incremental import IncrementalResult
from sif.search.bm25 import BM25Searcher
from sif.search.context_attach import enrich_results
from sif.search.hybrid import PREFIX_ROUTES, SearchPipeline, search_dimension_error
from sif.search.suggest import SuggestionEngine
from sif.utils.logging import get_logger, set_quiet


console = Console()
# D-07 stderr contract: refresh notices/warnings must never pollute stdout,
# which stays clean for --json/--csv piping (mcp.py console_err precedent).
console_err = Console(stderr=True)
logger = get_logger(__name__)

# Display truncation constants
_TITLE_MAX_LEN = 50
_CONTENT_MAX_LEN = 200
# The narrowest the Chunk column may become: an ellipsis, a file-name tail
# and the sequence. At or above it every per-chunk layout renders inside an
# 80-column console, because Rich restores a column to its floor after
# sharing out the width — which is where a sequence suffix is otherwise cut
# (G-19-1).
_CHUNK_MIN_WIDTH = 8
_PATH_SEPARATORS = ("/", "\\")
_ELLIPSIS = "\u2026"
# The default CSV header (D-12: the last column is the staleness boolean).
_CSV_HEADER = "rank,score,title,path,collection,vectors_stale"

# XML 1.0 Char production (W3C REC-xml §2.2): #x9 | #xA | #xD | [#x20-#xD7FF] |
# [#xE000-#xFFFD] | [#x10000-#x10FFFF]. This class is its forbidden complement:
# #x00-#x08, #x0B, #x0C, #x0E-#x1F, surrogates #xD800-#xDFFF, #xFFFE-#xFFFF.
_XML_1_0_INVALID = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _default_limit() -> int:
    """Resolve SIF_DEFAULT_LIMIT for the search commands' --limit default."""
    try:
        return get_settings().default_limit
    except ValidationError:
        return 10


def _resolve_limit(limit: int | None) -> int:
    """Use the configured default limit when --limit was not supplied."""
    return _default_limit() if limit is None else limit


def _current_identity(manager: Any) -> EmbedderIdentity | None:
    """Read the manager's full identity, tolerating an injected double.

    A real ``EmbeddingManager`` returns the loaded-model identity (D-06);
    a test/injected double without one yields ``None`` so no identity policy
    is invented for an embedder that was never described.
    """
    identity = manager.get_identity()
    return identity if isinstance(identity, EmbedderIdentity) else None


def _dimension_refusal(check: IdentityCheck, conn: sqlite3.Connection) -> click.ClickException:
    """Build the user-facing dimension remedy for a search-mode mismatch."""
    stored_dim = check.stored.dimension if check.stored is not None else schema_embedding_dim(conn)
    error = search_dimension_error(check, stored_dim)
    return click.ClickException(str(error))


def _embedder_error(error: Exception) -> click.ClickException:
    """Map an embedder load/embed failure to the command's clean error.

    ImportError keeps its install-remedy wording; any other failure names the
    model configuration. Both are user-facing ClickExceptions, so a backend
    failure never reaches the terminal as a raw traceback.
    """
    if isinstance(error, ImportError):
        return click.ClickException(f"Embedding backend not installed: {error}")
    return click.ClickException(f"Failed to load embedding model: {error}")


def _parse_filter_option(raw: str | None) -> FilterNode | None:
    """Parse the ``--filter`` JSON argument into the shared filter AST (D-01).

    Delegates to the one CLI adapter in :mod:`sif.cli.filter_options` so the
    search commands, ``collection metadata``, and any future surface share a
    single error mapping (D-17). Returning ``None`` is the only unfiltered
    signal.
    """
    return parse_filter_option(raw)


def _xml_sanitize(text: str) -> str:
    """Strip code points forbidden by the XML 1.0 Char production.

    Tab (#x9), LF (#xA), and CR (#xD) are preserved. #x7F-#x9F are legal per
    the production (only discouraged) and are NOT stripped.
    """
    return _XML_1_0_INVALID.sub("", text)


def _display_snippet(r: SearchResult, max_len: int = _CONTENT_MAX_LEN) -> str:
    """Return the display text for the Snippet table column.

    Prefers the pipeline-extracted snippet; falls back to the first BM25
    highlight when no snippet is present; returns the empty string when
    neither is available.
    """
    text = getattr(r, "snippet", None)
    if not text:
        highlights = getattr(r, "highlights", None) or []
        text = highlights[0] if highlights else ""
    if not text:
        return ""
    return text[:max_len] + "..." if len(text) > max_len else text


def format_results_json(results: list[Any]) -> str:
    """Format results as JSON."""
    return json.dumps(
        [r.to_dict() if hasattr(r, "to_dict") else r for r in results],
        indent=2,
        ensure_ascii=False,
    )


def _field(r: Any, name: str) -> Any:
    """Read a result field from a dict (--line-numbers path) or object row."""
    return r.get(name, "") if isinstance(r, dict) else getattr(r, name, "")


def _title_cell(r: Any) -> str:
    """Build the Title cell for a Rich table row (D-12, D-02).

    The title itself stays escape()d; a result whose vectors lag carries
    the dim inline annotation beside it — no new column. A deduped result
    whose document matched more than once carries the collapsed match
    count the same way. Both annotations are constant markup built from
    an integer (never document-derived text), so their markup is ours to
    write unescaped; only the title passes through escape().
    """
    title = str(_field(r, "title"))
    title = title[:_TITLE_MAX_LEN] + "..." if len(title) > _TITLE_MAX_LEN else title
    cell = escape(title)
    if _field(r, "vectors_stale"):
        cell += " [dim](stale vectors)[/dim]"
    chunk_matches = _field(r, "chunk_matches")
    if chunk_matches and chunk_matches > 1:
        cell += f" [dim]({chunk_matches} chunk matches)[/dim]"
    return cell


def _sequence_value(r: Any) -> str:
    """Return the row's ``sequence`` as text, or the empty string when it is ``None``."""
    sequence = _field(r, "sequence")
    return "" if sequence is None else str(sequence)


def _chunk_suffix(r: Any) -> str:
    """Return ``#`` plus the sequence for a chunk row, empty for a document-level row."""
    sequence = _sequence_value(r)
    return f"#{sequence}" if sequence else ""


def chunk_address(r: Any) -> str:
    """Return the plain-text ``path#sequence`` address (D-03 display form)."""
    return f"{_field(r, 'path')}{_chunk_suffix(r)}"


def _fit_head(text: str, suffix: str, budget: int) -> str:
    """Shorten ``text`` from the left so that ``text + suffix`` fits ``budget`` cells.

    The suffix is always kept whole. An over-long text becomes an ellipsis
    followed by the longest tail that begins right after a path separator and
    fits; when no separator-aligned tail fits, leading characters are dropped
    one at a time, down to an empty remainder. Widths are display cells, so a
    CJK path counts its double-width characters the way Rich does.
    """
    suffix_width = cell_len(suffix)
    if cell_len(text + suffix) <= budget:
        return text + suffix
    for start in range(1, len(text)):
        # Starts ascend, so the first fit is the longest separator-aligned tail.
        if (
            text[start - 1] in _PATH_SEPARATORS
            and cell_len(text[start:]) + 1 + suffix_width <= budget
        ):
            return _ELLIPSIS + text[start:] + suffix
    for start in range(1, len(text) + 1):
        if cell_len(text[start:]) + 1 + suffix_width <= budget:
            return _ELLIPSIS + text[start:] + suffix
    return _ELLIPSIS + suffix


class _ChunkAddress:
    """A ``path#sequence`` cell that keeps its sequence at any column width.

    Rich measures the cell at its full address and hands it the real column
    width at render time, when the path is shortened from the left
    (:func:`_fit_head`). The yielded ``Text`` parses no markup, so a
    document-derived path cannot inject Rich markup.
    """

    def __init__(self, path: str, suffix: str) -> None:
        self.path = path
        self.suffix = suffix

    def __rich_measure__(self, console: Console, options: ConsoleOptions) -> Measurement:
        width = cell_len(self.path + self.suffix)
        return Measurement(width, width)

    def __rich_console__(self, console: Console, options: ConsoleOptions) -> RenderResult:
        yield Text(_fit_head(self.path, self.suffix, max(options.max_width, 1)), no_wrap=True)


def _chunk_cell(r: Any) -> _ChunkAddress:
    """Build the Chunk cell for a per-chunk table row (D-03).

    The display form is ``path#sequence`` when the row carries a chunk
    sequence, falling back to the document path for document-level rows
    (hybrid per-chunk pages can mix both).
    """
    return _ChunkAddress(str(_field(r, "path")), _chunk_suffix(r))


def _chunk_column(results: list[Any]) -> dict[str, Any]:
    """Return the ``add_column`` keywords for the per-chunk Chunk column.

    The floor is the narrower of ``_CHUNK_MIN_WIDTH`` and the widest address
    on the page, so the suffix is not ellipsized and the column never
    reserves more than the page needs. Keep the floor at 8: a higher floor is
    restored by Rich after the width is shared out and pushes the table past
    the console, where the terminal crops the right-hand columns.
    """
    widest = max((cell_len(chunk_address(r)) for r in results), default=0)
    return {"style": "magenta", "min_width": min(_CHUNK_MIN_WIDTH, widest)}


def _unique_paths(results: list[Any]) -> list[str]:
    """Return each result's ``path`` once, in first-occurrence order (D-03)."""
    return list(dict.fromkeys(str(_field(r, "path")) for r in results))


def _resolve_collections(
    db: Database,
    collection: tuple[str, ...],
    search_all: bool,
) -> list[Collection]:
    """Resolve the collections a search targets, preserving trio semantics (D-04).

    ``-c`` resolves names via ``get_by_name`` (unknown names silently
    skipped — today's behavior), ``--all`` resolves every collection while
    the search itself stays unfiltered, and the default targets enabled
    collections. The returned objects feed both the search's
    ``collection_ids`` and the pre-search drift walk.
    """
    with db.connection:
        repo = CollectionRepository(db.connection)
        if collection:
            resolved: list[Collection] = []
            for name in collection:
                coll = repo.get_by_name(name)
                if coll:
                    resolved.append(coll)
            return resolved
        if search_all:
            return repo.list_all()
        return repo.list_enabled()


def _refresh_notice(result: IncrementalResult) -> str:
    """Build the D-07 under-cap refresh notice from actual outcomes (WR-02).

    Names what the refresh really did — added+updated files were refreshed,
    removed documents were removed — instead of the pre-refresh drift count,
    which claimed deletions and no-op checksum skips as "refreshed". Parse
    failures are named too (WR-01): a refresh that could not re-read a
    drifted file must never be announced as a clean one.
    """
    parts = [f"refreshed {result.added + result.updated} files"]
    if result.removed:
        parts.append(f"removed {result.removed}")
    if result.failed:
        parts.append(f"{result.failed} failed to parse")
    return f"{', '.join(parts)} (bm25) before search"


def _pre_search_refresh(
    db: Database,
    index_path: Path,
    collections: list[Collection],
    *,
    quiet: bool,
    no_refresh: bool = False,
) -> None:
    """Run the LIVE-10 pre-search drift check for one search command (D-01..D-07).

    One read-only stat walk decides; only an under-cap drift burst ever
    writes or opens the index lock. All notices ride stderr (``console_err``)
    so ``--json``/``--csv`` stdout stays pipeable, and ``-q`` suppresses
    them. ``no_refresh`` (the ``--no-refresh`` flag) and
    ``SIF_SEARCH_REFRESH_ENABLED=0`` skip the check entirely. Drift is
    never a search error (D-05): even a refresh failure only warns and the
    search proceeds on the current index.
    """
    if no_refresh:
        return
    from sif.config.settings import get_settings  # noqa: PLC0415

    try:
        settings = get_settings()
    except Exception:
        # The check is best-effort: bad global config (e.g. an invalid
        # reranker type irrelevant to BM25 search) must not break
        # `sif search`, which never touched settings before this check.
        # query/vsearch surface the same error cleanly at their own embedder
        # settings touchpoints.
        logger.debug("Pre-search refresh skipped: settings unavailable", exc_info=True)
        return
    if not settings.search_refresh_enabled:
        return
    try:
        report = detect_drift(db.connection, collections)
        if report.total_count == 0:
            # SC2 clean path: silence, no writes, no lock — decided before
            # the cap is ever consulted.
            return
        if report.total_count > settings.search_refresh_max_files:
            # D-05/D-06 count-first: no refresh, no lock — warn and search.
            if not quiet:
                console_err.print(
                    f"[yellow]index drift: {report.total_count} changed files "
                    f"exceeds the pre-search refresh cap "
                    f"({settings.search_refresh_max_files}) — run "
                    "'sif index update' to refresh; searching the current "
                    "index[/yellow]",
                )
        else:
            result = refresh_drifted(
                index_path,
                db.connection,
                {c.id: c for c in collections},
                report,
                lock_timeout=settings.lock_wait_timeout,
            )
            if not quiet:
                # WR-01: parse failures turn the dim notice into a yellow
                # warning — still exactly one stderr line (D-07), stdout
                # untouched, -q-suppressible, silent on the clean path.
                style = "yellow" if result.failed else "dim"
                console_err.print(f"[{style}]{_refresh_notice(result)}[/{style}]")
    except Exception:
        # D-05: a refresh failure surfaces as a warning; the search itself
        # proceeds on the current index.
        logger.warning(
            "Pre-search drift refresh failed; searching current index",
            exc_info=True,
        )
        if not quiet:
            console_err.print(
                "[yellow]Pre-search refresh failed; searching the current index[/yellow]",
            )


def _warn_stale_results(results: list[Any], *, quiet: bool) -> None:
    """Print the D-13 remedy hint after results when any result's vectors lag.

    Exactly one stderr line (``console_err`` — stdout stays clean for
    ``--json``/``--csv`` pipes); ``-q`` suppresses it, matching the 14-01
    notice contract. The count uses the same dual-shape ``_field`` reader
    as the format battery, so both SearchResult rows and dict rows count.
    """
    if quiet:
        return
    stale_count = sum(1 for r in results if _field(r, "vectors_stale"))
    if stale_count:
        hint = f"{stale_count} results have stale vectors — run 'sif index embed' to refresh"
        console_err.print(f"[yellow]{hint}[/yellow]")


def _zero_result_suggestions(conn: Any, query: str, results: list[Any]) -> list[str]:
    """Compute D-05 did-you-mean only when the search returned nothing (SC2).

    The engine is built on the already-open connection — the zero-result
    path is the only one that pays its cost (D-05). Any failure is fail-soft
    with a warning: a suggestion problem must never fail a search (Pitfall
    10 posture). Suggestions are display-only; the query is never rewritten.
    """
    if results:
        return []
    try:
        return SuggestionEngine(conn).did_you_mean(query)
    except Exception:
        logger.warning("Did-you-mean computation failed", exc_info=True)
        return []


def _record_query_history(
    conn: Any,
    query: str,
    results: list[Any],
    collections: list[Collection],
    settings: Any | None = None,
) -> None:
    """Persist one executed-search row, opt-out aware and fail-soft (D-08..D-10).

    ``SIF_QUERY_HISTORY_ENABLED=0`` skips the write entirely. ``search_cmd``
    has no settings object in scope, so the hook does its own best-effort
    settings read (the ``_pre_search_refresh`` precedent: unrelated bad
    config must never break BM25 search). A history failure NEVER fails the
    search — the write is short CRUD outside the flock (Phase 11 D-01).
    """
    try:
        if settings is None:
            from sif.config.settings import get_settings  # noqa: PLC0415

            settings = get_settings()
        if not settings.query_history_enabled:
            return
        QueryLogRepository(conn).add(
            QueryLogEntry(
                query=query,
                result_count=len(results),
                collections=[c.name for c in collections],
            ),
            keep=settings.query_history_limit,
        )
    except Exception:
        logger.warning("Query history write failed", exc_info=True)


def _dym_line(suggestions: list[str]) -> str:
    """Markup-safe 'Did you mean' line body for vocab-derived suggestions."""
    rendered = ", ".join(escape(suggestion) for suggestion in suggestions)
    return f"[yellow]Did you mean: {rendered}?[/yellow]"


def _print_dym_stdout(suggestions: list[str]) -> None:
    """Table-mode DYM line on stdout after 'No results found.' (T-15-06)."""
    if suggestions:
        console.print(_dym_line(suggestions))


def _print_dym_stderr(suggestions: list[str], *, quiet: bool) -> None:
    """Machine-mode DYM notice on stderr only — stdout stays pipeable."""
    if suggestions and not quiet:
        console_err.print(_dym_line(suggestions))


def _json_with_suggestions(results: list[Any], query: str, suggestions: list[str]) -> str:
    """Conditional zero-result JSON object; plain array otherwise (Pitfall 5).

    The documented ``[]`` contract is preserved when there are no
    suggestions (the no-forced-DYM case); only a zero-result search WITH
    suggestions wraps into ``{"query", "results": [], "suggestions"}``.
    """
    if not results and suggestions:
        return json.dumps(
            {"query": query, "results": [], "suggestions": suggestions},
            indent=2,
            ensure_ascii=False,
        )
    return format_results_json(results)


def format_results_csv(results: list[Any], *, per_chunk: bool = False) -> str:
    """Format results as CSV.

    Accepts raw SearchResult objects and the dict rows produced by
    add_line_numbers_to_results (--line-numbers). Uses csv.writer so
    embedded quotes and commas are escaped correctly. ``per_chunk`` adds a
    last ``sequence`` column and writes each chunk row's ``path#sequence``
    address in ``path``; a document-level row keeps the plain path and an
    empty ``sequence`` (D-03).
    """
    buf = io.StringIO()
    # D-12: one extra column carries the staleness boolean (fixed literal).
    buf.write(f"{_CSV_HEADER},sequence\n" if per_chunk else f"{_CSV_HEADER}\n")
    writer = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n")
    for r in results:
        row = [
            _field(r, "rank"),
            f"{float(_field(r, 'score')):.4f}",
            _field(r, "title"),
            chunk_address(r) if per_chunk else _field(r, "path"),
            _field(r, "collection_name"),
            "true" if _field(r, "vectors_stale") else "false",
        ]
        if per_chunk:
            row.append(_sequence_value(r))
        writer.writerow(row)
    return buf.getvalue().rstrip("\n")


def format_results_md(results: list[Any], query: str, *, per_chunk: bool = False) -> str:
    """Format results as Markdown.

    ``per_chunk`` shows each chunk row's ``path#sequence`` address on the
    Path line and adds a Sequence line holding the bare sequence (D-03).
    Without it, a row that carries a sequence renders exactly as before.
    """
    lines = [f"# Search Results: {query}", ""]
    for r in results:
        # D-12: the stale result's title line carries the inline annotation
        # (plain text, mirroring the Rich table's dim marker).
        title = f"## {_field(r, 'rank')}. {_field(r, 'title')}"
        if _field(r, "vectors_stale"):
            title += " (stale vectors)"
        lines.append(title)
        lines.append(f"- **Score:** {float(_field(r, 'score')):.4f}")
        lines.append(f"- **Path:** `{chunk_address(r) if per_chunk else _field(r, 'path')}`")
        sequence = _sequence_value(r)
        if per_chunk and sequence:
            lines.append(f"- **Sequence:** {sequence}")
        lines.append(f"- **Collection:** {_field(r, 'collection_name')}")
        if hasattr(r, "get") and r.get("line_numbers"):
            lines.append(f"- **Line Numbers:** `{r.get('line_numbers')}`")
        elif hasattr(r, "line_numbers") and r.line_numbers:
            lines.append(f"- **Line Numbers:** `{r.line_numbers}`")
        if hasattr(r, "highlights") and r.highlights:
            lines.append("")
            lines.append("> " + "\n> ".join(r.highlights[:3]))
        lines.append("")
    return "\n".join(lines)


def format_results_xml(results: list[Any], query: str, *, per_chunk: bool = False) -> str:
    """Format results as XML.

    ``per_chunk`` puts each chunk row's ``path#sequence`` address in the
    ``path`` element and adds a ``sequence`` element right after it (D-03).
    Without it, a row that carries a sequence renders exactly as before.
    """
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f"<search query={quoteattr(_xml_sanitize(query))}>",
    ]
    for r in results:
        score = f"{float(_field(r, 'score')):.4f}"
        # D-12: fixed boolean literal attribute (T-14-06) — never
        # document-derived text, so the _xml_sanitize/quoteattr discipline
        # for the other attributes is untouched.
        stale_attr = "true" if _field(r, "vectors_stale") else "false"
        lines.append(
            f'  <result rank="{_field(r, "rank")}" score="{score}" vectors_stale="{stale_attr}">'
        )
        lines.append(f"    <title>{xml_escape(_xml_sanitize(str(_field(r, 'title'))))}</title>")
        path = chunk_address(r) if per_chunk else _field(r, "path")
        lines.append(f"    <path>{xml_escape(_xml_sanitize(str(path)))}</path>")
        sequence = _sequence_value(r)
        if per_chunk and sequence:
            lines.append(f"    <sequence>{xml_escape(_xml_sanitize(sequence))}</sequence>")
        lines.append(
            f"    <collection>{xml_escape(_xml_sanitize(str(_field(r, 'collection_name'))))}"
            "</collection>"
        )
        if hasattr(r, "get") and r.get("line_numbers"):
            lines.append(
                f"    <line_numbers>{xml_escape(_xml_sanitize(str(r.get('line_numbers'))))}"
                "</line_numbers>"
            )
        elif hasattr(r, "line_numbers") and r.line_numbers:
            lines.append(
                f"    <line_numbers>{xml_escape(_xml_sanitize(str(r.line_numbers)))}</line_numbers>"
            )
        lines.append("  </result>")
    lines.append("</search>")
    return "\n".join(lines)


@click.group("search")
def search_group() -> None:
    """Search commands."""
    pass


@search_group.command("search")
@click.argument("query")
@click.option(
    "-n",
    "--limit",
    # WR-02 (19 REVIEW): reject < 1 — a negative SQLite LIMIT means "no
    # limit", and search/vsearch/query must agree on the page-size contract.
    type=click.IntRange(min=1),
    default=None,
    help="Number of results (default: SIF_DEFAULT_LIMIT or 10)",
)
@click.option(
    "--offset",
    type=click.IntRange(min=0),
    default=0,
    help="Result offset for pagination (default: 0)",
)
@click.option(
    "--filter",
    "filter_json",
    default=None,
    metavar="<json>",
    help="Metadata filter as a JSON AST (qmd-compatible).",
)
@click.option("-c", "--collection", multiple=True, help="Collection to search")
@click.option("--all", "search_all", is_flag=True, help="Search all collections")
@click.option(
    "--min-score",
    default=0.0,
    help=(
        "Keep matches scoring at least this value (0-1, higher is a stronger match); "
        "0 keeps all, 1 or more keeps none"
    ),
)
@click.option("--full", is_flag=True, help="Include full content")
@click.option("--explain", is_flag=True, help="Show search explanation")
@click.option("--line-numbers", is_flag=True, help="Show line numbers in content")
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
@click.option("--csv", "output_csv", is_flag=True, help="Output as CSV")
@click.option("--md", "output_md", is_flag=True, help="Output as Markdown")
@click.option("--xml", "output_xml", is_flag=True, help="Output as XML")
@click.option("--files", "output_files", is_flag=True, help="Output file paths only")
@click.option("--no-refresh", is_flag=True, help="Skip the pre-search drift refresh check")
@click.option("-q", "--quiet", is_flag=True, help="Suppress non-error output")
@click.pass_context
def search_cmd(  # noqa: C901, PLR0912, PLR0913, PLR0915
    ctx: click.Context,
    query: str,
    limit: int | None,
    offset: int,
    filter_json: str | None,
    collection: tuple[str, ...],
    search_all: bool,
    min_score: float,
    full: bool,
    explain: bool,
    line_numbers: bool,
    output_json: bool,
    output_csv: bool,
    output_md: bool,
    output_xml: bool,
    output_files: bool,
    no_refresh: bool,
    quiet: bool,
) -> None:
    """Search documents using BM25."""
    index_path = ctx.obj["index_path"]
    limit = _resolve_limit(limit)
    # Parse/validate before opening the database so a bad filter never pays a
    # schema init or drift walk (D-17).
    filter_node = _parse_filter_option(filter_json)
    quiet = quiet or ctx.obj.get("quiet", False)
    if quiet:
        set_quiet(True)

    if not index_path.exists():
        if not quiet:
            console.print("[yellow]No index found. Run 'sif index update' first.[/yellow]")
        return

    with open_initialized_database(index_path, Database) as db:
        # Build options
        options = SearchOptions(
            limit=limit,
            offset=offset,
            min_score=min_score,
            include_content=full,
            include_highlights=True,
            filter=filter_node,
        )

        # Collection scope (D-04): resolve once for both the search filter
        # and the pre-search drift walk; --all keeps the search unfiltered.
        collections = _resolve_collections(db, collection, search_all)
        options.collection_ids = None if search_all else [c.id for c in collections]

        # Pre-search drift refresh (LIVE-10): after resolution, before
        # searcher construction (D-01 CLI-layer placement — bench and the
        # MCP server never see this check).
        _pre_search_refresh(
            db,
            Path(index_path),
            collections,
            quiet=quiet,
            no_refresh=no_refresh,
        )

        # Search
        with db.connection:
            searcher = BM25Searcher(db.connection)
            results = searcher.search(query, options)
            # CORR-05 (Plan 19-04): searchers return raw results; this direct
            # BM25 exit owns exactly one enrichment so table/JSON/CSV/XML
            # output keeps context descriptions and staleness markers.
            # EMB-01: BM25-only commands neither warn nor mark — they never
            # construct or evaluate the embedder identity check.
            results = enrich_results(db.connection, results)
            # D-05/SC2: only the zero-result path pays the DYM cost.
            suggestions = _zero_result_suggestions(db.connection, query, results)
            # D-08: one history row for an executed search (fail-soft).
            _record_query_history(db.connection, query, results, collections)

        # Output results
        if output_files or (quiet and not any([output_json, output_csv, output_md, output_xml])):
            for r in results:
                click.echo(r.path)
            _print_dym_stderr(suggestions, quiet=quiet)
        elif output_json:
            click.echo(
                _json_with_suggestions(
                    add_line_numbers_to_results([r.to_dict() for r in results])
                    if line_numbers
                    else results,
                    query,
                    suggestions,
                ),
            )
        elif output_csv:
            click.echo(
                format_results_csv(
                    add_line_numbers_to_results([r.to_dict() for r in results])
                    if line_numbers
                    else results,
                ),
            )
            _print_dym_stderr(suggestions, quiet=quiet)
        elif output_md:
            click.echo(
                format_results_md(
                    add_line_numbers_to_results([r.to_dict() for r in results])
                    if line_numbers
                    else results,
                    query,
                ),
            )
            _print_dym_stderr(suggestions, quiet=quiet)
        elif output_xml:
            click.echo(
                format_results_xml(
                    add_line_numbers_to_results([r.to_dict() for r in results])
                    if line_numbers
                    else results,
                    query,
                ),
            )
            _print_dym_stderr(suggestions, quiet=quiet)
        else:
            # Rich table output
            if not results:
                if not quiet:
                    console.print("[yellow]No results found.[/yellow]")
                    _print_dym_stdout(suggestions)
                return

            table = Table(title=f'Search Results: "{escape(query)}"')
            table.add_column("#", style="cyan", justify="right")
            table.add_column("Score", style="green", justify="right")
            table.add_column("Title", style="yellow")
            table.add_column("Collection", style="blue")
            table.add_column("Snippet", style="white")
            if line_numbers and any(getattr(r, "content", None) for r in results):
                table.add_column("Content", style="white")

            for r in results:
                row = [
                    str(r.rank),
                    f"{r.score:.4f}",
                    _title_cell(r),
                    escape(r.collection_name),
                    escape(_display_snippet(r)),
                ]
                if line_numbers and (content := getattr(r, "content", None)):
                    content = prepend_line_numbers(content)
                    if len(content) > _CONTENT_MAX_LEN:
                        content = content[:_CONTENT_MAX_LEN] + "..."
                    row.append(escape(content))
                table.add_row(*row)

            console.print(table)

            if explain:
                console.print(f"\n[dim]Query: {escape(query)}[/dim]")
                console.print(f"[dim]Results: {len(results)}[/dim]")

        # D-13: one stderr remedy hint after the results; -q suppresses it.
        _warn_stale_results(results, quiet=quiet)


@search_group.command("vsearch")
@click.argument("query")
@click.option(
    "-n",
    "--limit",
    # WR-02 (19 REVIEW): reject < 1 — a negative SQLite LIMIT means "no
    # limit", and search/vsearch/query must agree on the page-size contract.
    type=click.IntRange(min=1),
    default=None,
    help="Number of results (default: SIF_DEFAULT_LIMIT or 10)",
)
@click.option(
    "--offset",
    type=click.IntRange(min=0),
    default=0,
    help="Result offset for pagination (default: 0)",
)
@click.option(
    "--filter",
    "filter_json",
    default=None,
    metavar="<json>",
    help="Metadata filter as a JSON AST (qmd-compatible).",
)
@click.option("-c", "--collection", multiple=True, help="Collection to search")
@click.option("--all", "search_all", is_flag=True, help="Search all collections")
@click.option(
    "--min-score",
    default=0.0,
    help=(
        "Keep matches whose vector similarity reaches this value "
        "(0-1, higher is a stronger match); 0 keeps all"
    ),
)
@click.option("--full", is_flag=True, help="Include full content")
@click.option(
    "--per-chunk",
    is_flag=True,
    help="Return one row per matched chunk instead of one row per document",
)
@click.option("--line-numbers", is_flag=True, help="Show line numbers in content")
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
@click.option(
    "--model-type",
    type=click.Choice(["sentence_transformers", "gguf", "openai", "modelscope"]),
    help="Embedding model type override",
)
@click.option("--no-refresh", is_flag=True, help="Skip the pre-search drift refresh check")
@click.option("-q", "--quiet", is_flag=True, help="Suppress non-error output")
@click.pass_context
def vsearch_cmd(  # noqa: C901, PLR0912, PLR0913, PLR0915
    ctx: click.Context,
    query: str,
    limit: int | None,
    offset: int,
    collection: tuple[str, ...],
    search_all: bool,
    min_score: float,
    full: bool,
    line_numbers: bool,
    output_json: bool,
    model_type: str | None = None,
    no_refresh: bool = False,
    quiet: bool = False,
    per_chunk: bool = False,
    filter_json: str | None = None,
) -> None:
    """Search documents using vector similarity."""
    index_path = ctx.obj["index_path"]
    limit = _resolve_limit(limit)
    # Parse/validate before opening the database so a bad filter never pays a
    # schema init or drift walk (D-17), matching `sif search search`.
    filter_node = _parse_filter_option(filter_json)
    quiet = quiet or ctx.obj.get("quiet", False)
    if quiet:
        set_quiet(True)

    if not index_path.exists():
        if not quiet:
            console.print(
                "[yellow]No index found. Run 'sif index update' and "
                "'sif index embed' first.[/yellow]",
            )
        return

    from pydantic import ValidationError  # noqa: PLC0415

    from sif.config.settings import get_settings  # noqa: PLC0415
    from sif.embedding.manager import EmbeddingManager  # noqa: PLC0415
    from sif.search.vector import VectorSearcher  # noqa: PLC0415

    # Same guard as query_cmd: when --index IS passed the group default
    # never runs, so this command must convert invalid config into a
    # clean ClickException itself.
    try:
        settings = get_settings()
    except ValidationError as e:
        raise click.ClickException(str(e)) from e
    if model_type:
        settings = settings.model_copy(update={"model_type": model_type})

    try:
        manager = EmbeddingManager.from_settings(settings)
    except Exception as e:
        raise _embedder_error(e) from e

    with open_initialized_database(index_path, Database) as db:
        options = SearchOptions(
            limit=limit,
            offset=offset,
            min_score=min_score,
            include_content=full,
            include_highlights=True,
            per_chunk=per_chunk,
            filter=filter_node,
        )

        # Collection scope (D-04): resolve once for both the search filter
        # and the pre-search drift walk; --all keeps the search unfiltered.
        collections = _resolve_collections(db, collection, search_all)
        options.collection_ids = None if search_all else [c.id for c in collections]

        # EMB-01: the search-mode identity check owns the vsearch policy
        # before any vector work — including the query embedding below. A
        # same-dimension swap warns once and marks every result; a width
        # disagreement makes a vector result impossible, so it fails with the
        # remedy (D-03/D-05) without paying a model load or a remote call for
        # a query that can never be vector-searched.
        try:
            current_identity = _current_identity(manager)
        except Exception as e:
            raise _embedder_error(e) from e
        identity_check: IdentityCheck | None = None
        if current_identity is not None:
            identity_check = check_identity(db.connection, current_identity, mode="search")
            if identity_check.dimension_mismatch:
                if identity_check.stored is not None:
                    warn_identity_mismatch_once(identity_check.stored, identity_check.current)
                raise _dimension_refusal(identity_check, db.connection)
            if identity_check.untrusted and identity_check.stored is not None:
                warn_identity_mismatch_once(identity_check.stored, identity_check.current)

        # D-06: the vsearch query leg takes the query role; a concrete manager
        # exposes ``embed_query`` at class level, protocol doubles fall back.
        try:
            query_embedding = manager.embed_query(query)
        except Exception as e:
            raise _embedder_error(e) from e

        # Pre-search drift refresh (LIVE-10): always run even when a watch
        # or daemon is live (D-03 — the check doubles as the event-overflow
        # backstop; when watch already handled everything, the stat-decides
        # walk finds zero drift).
        _pre_search_refresh(
            db,
            Path(index_path),
            collections,
            quiet=quiet,
            no_refresh=no_refresh,
        )

        with db.connection:
            # Constructor-only guard (14-WR-02/04): a missing sqlite-vec extension
            # is a foreseeable install problem, not a search failure. The search
            # call below stays OUTSIDE this try so execution-stage RuntimeErrors
            # never acquire the install remedy (Pitfall 4).
            try:
                searcher = VectorSearcher(db.connection, len(query_embedding))
            except RuntimeError as e:
                raise click.ClickException(sqlite_vec_remedy(e)) from e
            results = searcher.search(query_embedding, options)
            # CORR-05 (Plan 19-04): the direct vector exit owns exactly one
            # enrichment (the pipeline is not involved on this path).
            if identity_check is not None and identity_check.untrusted:
                results = enrich_results(db.connection, results, vectors_untrusted=True)
            else:
                results = enrich_results(db.connection, results)
            # D-05/SC2: only the zero-result path pays the DYM cost.
            suggestions = _zero_result_suggestions(db.connection, query, results)
            # D-08: one history row for an executed search (fail-soft).
            _record_query_history(db.connection, query, results, collections, settings=settings)

        if quiet and not output_json:
            # D-03: a per-chunk page lists each path once (one document can
            # hold several rows of the page); a default page keeps one line
            # per row.
            paths = _unique_paths(results) if per_chunk else [r.path for r in results]
            for path in paths:
                click.echo(path)
            _print_dym_stderr(suggestions, quiet=quiet)
        elif output_json:
            click.echo(
                _json_with_suggestions(
                    add_line_numbers_to_results([r.to_dict() for r in results])
                    if line_numbers
                    else results,
                    query,
                    suggestions,
                ),
            )
        else:
            if not results:
                if not quiet:
                    console.print("[yellow]No results found.[/yellow]")
                    _print_dym_stdout(suggestions)
                return

            table = Table(title=f'Vector Search Results: "{escape(query)}"')
            table.add_column("#", style="cyan", justify="right")
            table.add_column("Score", style="green", justify="right")
            table.add_column("Title", style="yellow")
            if per_chunk:
                # D-03: chunk identity must be addressable in the table;
                # the existing layout has no path column, so per-chunk mode
                # adds one chunk cell rather than hiding path#sequence. The
                # cell keeps the sequence on an 80-column terminal (G-19-1).
                table.add_column("Chunk", **_chunk_column(results))
            table.add_column("Collection", style="blue")
            if line_numbers and any(getattr(r, "content", None) for r in results):
                table.add_column("Content", style="white")

            for r in results:
                row = [
                    str(r.rank),
                    f"{r.score:.4f}",
                    _title_cell(r),
                ]
                if per_chunk:
                    row.append(_chunk_cell(r))
                row.append(escape(r.collection_name))
                if line_numbers and (content := getattr(r, "content", None)):
                    content = prepend_line_numbers(content)
                    if len(content) > _CONTENT_MAX_LEN:
                        content = content[:_CONTENT_MAX_LEN] + "..."
                    row.append(escape(content))
                table.add_row(*row)

            console.print(table)

        # D-13: one stderr remedy hint after the results; -q suppresses it.
        _warn_stale_results(results, quiet=quiet)


@search_group.command("query")
@click.argument("query")
@click.option(
    "-n",
    "--limit",
    # WR-02 (19 REVIEW): reject < 1 — a negative SQLite LIMIT means "no
    # limit", and search/vsearch/query must agree on the page-size contract.
    type=click.IntRange(min=1),
    default=None,
    help="Number of results (default: SIF_DEFAULT_LIMIT or 10)",
)
@click.option(
    "--offset",
    type=click.IntRange(min=0),
    default=0,
    help="Result offset for pagination (default: 0)",
)
@click.option(
    "--filter",
    "filter_json",
    default=None,
    metavar="<json>",
    help="Metadata filter as a JSON AST (qmd-compatible).",
)
@click.option("-c", "--collection", multiple=True, help="Collection to search")
@click.option("--all", "search_all", is_flag=True, help="Search all collections")
@click.option(
    "--min-score",
    default=0.0,
    help=(
        "Each leg keeps matches scoring at least this value on its own scale: the BM25 "
        "score (0-1, higher is a stronger match) for lexical matches and the vector "
        "similarity for semantic ones; the fused hybrid score of a result is never "
        "compared with it; 0 keeps all"
    ),
)
@click.option("--full", is_flag=True, help="Include full content")
@click.option("--explain", is_flag=True, help="Show score breakdowns across pipeline stages")
# A3 waiver (D-10 calls the cap setting-only): the -C flag pre-exists in the
# shipped CLI, so it is RETAINED with a settings-resolving default (None ->
# SIF_RERANK_CANDIDATE_LIMIT) rather than removed, and no other cap flag is
# added. The 1..200 Click range stays — narrowing it would be a user-visible
# breaking change — so the D-10 bound is enforced at resolution instead.
@click.option(
    "-C",
    "--candidate-limit",
    default=None,
    type=click.IntRange(1, 200),
    help="Reranker candidate pool size "
    "(default: SIF_RERANK_CANDIDATE_LIMIT or 20; clamped to 5-50)",
)
@click.option(
    "--rerank",
    is_flag=True,
    help="Rerank results (default: SIF_RERANK_ENABLED or false)",
)
@click.option(
    "--anchor",
    is_flag=True,
    help="Expand the BM25 leg with deterministic rule anchors "
    "(default: off; the anchor: prefix is equivalent)",
)
@click.option("--intent", help="Search intent hint for query expansion")
@click.option(
    "--rrf-k",
    type=click.IntRange(1, None),
    default=None,
    help="RRF k constant for hybrid fusion (default: SIF_RRF_K or 60)",
)
@click.option(
    "--bm25-weight",
    type=click.FloatRange(0, min_open=True),
    default=None,
    help="BM25 fusion weight (default: SIF_BM25_WEIGHT or 1.0)",
)
@click.option(
    "--vector-weight",
    type=click.FloatRange(0, min_open=True),
    default=None,
    help="Vector fusion weight (default: SIF_VECTOR_WEIGHT or 1.0)",
)
@click.option(
    "--per-chunk",
    is_flag=True,
    help="Return one row per matched chunk instead of one row per document",
)
@click.option("--line-numbers", is_flag=True, help="Show line numbers in content")
@click.option(
    "--json",
    "output_json",
    is_flag=True,
    help=(
        "Output as JSON; each result's route (hybrid, bm25_only, vector_only) "
        "names the scale its score follows"
    ),
)
@click.option("--csv", "output_csv", is_flag=True, help="Output as CSV")
@click.option("--md", "output_md", is_flag=True, help="Output as Markdown")
@click.option("--xml", "output_xml", is_flag=True, help="Output as XML")
@click.option("--files", "output_files", is_flag=True, help="Output file paths only")
@click.option(
    "--model-type",
    type=click.Choice(["sentence_transformers", "gguf", "openai", "modelscope"]),
    help="Embedding model type override",
)
@click.option("--no-refresh", is_flag=True, help="Skip the pre-search drift refresh check")
@click.option("-q", "--quiet", is_flag=True, help="Suppress non-error output")
@click.pass_context
def query_cmd(  # noqa: C901, PLR0912, PLR0913, PLR0915
    ctx: click.Context,
    query: str,
    limit: int | None,
    offset: int,
    collection: tuple[str, ...],
    search_all: bool,
    min_score: float,
    full: bool,
    explain: bool,
    candidate_limit: int | None,
    intent: str | None,
    line_numbers: bool,
    output_json: bool,
    output_csv: bool,
    output_md: bool,
    output_xml: bool,
    output_files: bool,
    rrf_k: int | None = None,
    bm25_weight: float | None = None,
    vector_weight: float | None = None,
    model_type: str | None = None,
    no_refresh: bool = False,
    rerank: bool = False,
    anchor: bool = False,
    quiet: bool = False,
    per_chunk: bool = False,
    filter_json: str | None = None,
) -> None:
    """Search documents using hybrid approach (BM25 + Vector + RRF).

    This is the recommended search command for best results.
    """
    index_path = ctx.obj["index_path"]
    limit = _resolve_limit(limit)
    # Parse/validate before opening the database so a bad filter never pays a
    # schema init or drift walk (D-17), matching `sif search search`.
    filter_node = _parse_filter_option(filter_json)
    quiet = quiet or ctx.obj.get("quiet", False)
    if quiet:
        set_quiet(True)

    if not index_path.exists():
        if not quiet:
            console.print("[yellow]No index found. Run 'sif index update' first.[/yellow]")
        return

    with open_initialized_database(index_path, Database) as db:
        # Settings touchpoint (Phase 15: loaded above the options build so the
        # fusion knobs can resolve flag > SIF_ setting > default, D-03). When
        # --index IS passed the group default never runs, so this is the first
        # settings touchpoint and must convert invalid config itself (WR-09).
        from pydantic import ValidationError  # noqa: PLC0415

        from sif.config.settings import (  # noqa: PLC0415
            get_settings,
            resolve_candidate_limit,
        )

        try:
            settings = get_settings()
        except ValidationError as e:
            raise click.ClickException(str(e)) from e

        # Build options; fusion knobs resolve flag > SIF_ setting > default.
        # Flag defaults are None (never the literal) or precedence dies
        # (RESEARCH Pattern 3). candidate_limit resolves through the same
        # clamp the bench command uses (Plan 04), so a mocked settings object
        # can never inject a non-int into the plain SearchOptions dataclass.
        options = SearchOptions(
            limit=limit,
            offset=offset,
            min_score=min_score,
            include_content=full,
            include_highlights=True,
            explain=explain,
            candidate_limit=resolve_candidate_limit(candidate_limit, settings),
            intent=intent,
            rrf_k=rrf_k if rrf_k is not None else settings.rrf_k,
            bm25_weight=bm25_weight if bm25_weight is not None else settings.bm25_weight,
            vector_weight=(vector_weight if vector_weight is not None else settings.vector_weight),
            per_chunk=per_chunk,
            filter=filter_node,
        )

        # Collection scope (D-04): resolve once for both the search filter
        # and the pre-search drift walk; --all keeps the search unfiltered.
        collections = _resolve_collections(db, collection, search_all)
        options.collection_ids = None if search_all else [c.id for c in collections]

        # Pre-search drift refresh (LIVE-10): always run even when a watch
        # or daemon is live (D-03 — the check doubles as the event-overflow
        # backstop; when watch already handled everything, the stat-decides
        # walk finds zero drift).
        _pre_search_refresh(
            db,
            Path(index_path),
            collections,
            quiet=quiet,
            no_refresh=no_refresh,
        )

        # Route-first (Phase 26, D-02/D-03): the --anchor flag and the anchor:
        # prefix are the same ANCHOR route. Only the text handed to the pipeline
        # carries the injected prefix; `query` (DYM/history/output) stays as the
        # user typed it, and a flag on an already-prefixed query injects once.
        pipeline_query = f"anchor:{query}" if anchor and not query.startswith("anchor:") else query
        route = next(
            (
                search_type
                for prefix, search_type in PREFIX_ROUTES.items()
                if pipeline_query.startswith(prefix)
            ),
            None,
        )
        anchor_route = route is SearchType.ANCHOR
        bm25_route = route is SearchType.BM25

        # D-12 (Phase 16): rerank is an explicit opt-in. Resolved before the
        # embedder/model load so the ANCHOR rejection below is zero-construction
        # by construction — no model, no reranker, no weights.
        rerank_requested = rerank or settings.rerank_enabled
        if anchor_route and rerank_requested:
            # D-01: ANCHOR is a pure BM25 single leg that returns before the
            # rerank step, so a reranker would be silently ignored. Reject the
            # unsupported combination instead of discarding the request or
            # constructing an unused model.
            raise click.UsageError(
                "--anchor cannot be combined with --rerank (or SIF_RERANK_ENABLED); "
                "the ANCHOR route is pure BM25 single-leg"
            )

        from sif.embedding.manager import EmbeddingManager  # noqa: PLC0415
        from sif.search.expansion import QueryExpansion  # noqa: PLC0415
        from sif.search.rerank import create_reranker  # noqa: PLC0415
        from sif.search.snippets import SmartSnippetExtractor  # noqa: PLC0415

        if model_type:
            settings = settings.model_copy(update={"model_type": model_type})

        # ANC-01 / issue #10: BM25 and ANCHOR are both pure BM25 single-leg
        # routes — SearchPipeline.search exits them before the vector and rerank
        # stages — so neither needs an embedder, an identity probe, an expander
        # or a reranker. Construct nothing at all, so a `lex:` query works on a
        # base install that has no embedding backend.
        #
        # A `lex:` query combined with --rerank (or SIF_RERANK_ENABLED) stays
        # accepted rather than rejected: the BM25 exit runs before the rerank
        # stage, so the flag was always inert here and no reranker is built for
        # it. Do not "fix" that into a UsageError — it would turn a working
        # invocation into a failure without changing a single result.
        anchor_resolver: Any = None
        if anchor_route or bm25_route:
            manager = None
            embedder = None
            embedding_dim = settings.embedding_dim
            current_identity: EmbedderIdentity | None = None
            identity_check: Callable[[sqlite3.Connection], IdentityCheck] | None = None
            query_expander = None
            reranker = None
            if anchor_route:
                # AnchorResolver construction loads no model and touches no
                # cache; resolution happens in the pipeline's ANCHOR branch
                # (26-02). Imported under this guard so a `lex:` query never
                # even imports the anchor module.
                from sif.search.anchor import AnchorResolver  # noqa: PLC0415

                anchor_resolver = AnchorResolver(db.connection, settings)
        else:
            # Load embedder for hybrid search
            try:
                manager = EmbeddingManager.from_settings(settings)
                manager.load_model()
                # IN-07 (index.py precedent): the loaded model already knows its
                # dim, so remote backends are never billed for a throwaway probe.
                model_dim = manager.get_model_info().get("embedding_dim")
                embedding_dim = (
                    model_dim if isinstance(model_dim, int) else len(manager.embed_single("probe"))
                )
            except ImportError as e:
                raise click.ClickException(f"Embedding backend not installed: {e}") from None
            except Exception as e:
                raise click.ClickException(f"Failed to load embedding model: {e}") from e

            # EMB-01: the pipeline evaluates this closure lazily, only on a
            # vector-touching route, so a BM25-only query never runs the check.
            # The full loaded-model identity is the search-mode `current`.
            current_identity = _current_identity(manager)
            identity_check = (
                partial(check_identity, current=current_identity, mode="search")
                if current_identity is not None
                else None
            )
            # Create optional components
            query_expander = QueryExpansion(embedding_manager=manager)

            reranker = None
            # The gate is checked BEFORE create_reranker so the off path is
            # zero-cost by construction — no model load, no optional-backend
            # import, no weights.
            if rerank_requested:
                try:
                    reranker = create_reranker(settings)
                except ImportError:
                    if not quiet:
                        console.print(
                            "[yellow]Reranker not available. "
                            'Install with: pip install "docsif[embed]"[/yellow]',
                        )
                # Defense in depth (REVIEW WR-09): a factory ValueError for an
                # unknown model_type must not escape as a raw traceback.
                except ValueError as e:
                    raise click.ClickException(str(e)) from e
            embedder = manager.model

        snippet_extractor = SmartSnippetExtractor(max_length=options.snippet_max_length)

        # Run-level anchor metadata (D-12). Only the ANCHOR route sets it; a
        # non-anchor pipeline is never asked for the attribute (a MagicMock's
        # auto-attribute would otherwise fabricate an anchor line).
        anchor_resolution = None

        # Search using pipeline
        with db.connection:
            # Constructor-only guard (14-WR-02/04): SearchPipeline constructs
            # HybridSearcher -> VectorSearcher, whose missing-extension
            # RuntimeError gets the install remedy. The execution-stage handler
            # below stays a SEPARATE block with plain wording (Pitfall 4).
            try:
                pipeline = SearchPipeline(
                    db.connection,
                    embedder=embedder,
                    query_expander=query_expander,
                    reranker=reranker,
                    snippet_extractor=snippet_extractor,
                    embedding_dim=embedding_dim,
                    default_search_type=settings.default_search_type,
                    identity_check=identity_check,
                    anchor_resolver=anchor_resolver,
                )
            except RuntimeError as e:
                raise click.ClickException(sqlite_vec_remedy(e)) from e
            try:
                results = pipeline.search(pipeline_query, options)
            except IdentityDimensionError as e:
                # EMB-01: the identity remedy is not an install problem — it
                # must never be routed through sqlite_vec_remedy.
                raise click.ClickException(str(e)) from e
            except RuntimeError as e:
                raise click.ClickException(str(e)) from e
            # D-12: read the run-level resolution only on the ANCHOR route.
            if anchor_route:
                anchor_resolution = pipeline.last_anchor_resolution
            # D-05/SC2: only the zero-result path pays the DYM cost; the hook
            # rides the post-results path and leaves WR-02 construction alone.
            # Both helpers keep the user's ORIGINAL query (D-03): the anchor:
            # prefix is pipeline-internal and must never reach DYM or history.
            suggestions = _zero_result_suggestions(db.connection, query, results)
            # D-08: one history row for an executed search (fail-soft).
            _record_query_history(db.connection, query, results, collections, settings=settings)

        # D-12/GEN-03: anchor cost metadata rides stderr only, and only when
        # --explain is set; machine-readable stdout and the result dict snapshot
        # stay byte-identical.
        if explain and anchor_resolution is not None:
            console_err.print(
                f"[dim]anchor: backend={anchor_resolution.backend} "
                f"calls={anchor_resolution.generator_calls} "
                f"hits={anchor_resolution.cache_hits} "
                f"fallback={anchor_resolution.fallback_reason or 'none'}[/dim]"
            )

        # Output results
        if output_files or (quiet and not any([output_json, output_csv, output_md, output_xml])):
            # D-03: a per-chunk page lists each path once (one document can
            # hold several rows of the page); a default page keeps one line
            # per row.
            paths = _unique_paths(results) if per_chunk else [r.path for r in results]
            for path in paths:
                click.echo(path)
            _print_dym_stderr(suggestions, quiet=quiet)
        elif output_json:
            click.echo(
                _json_with_suggestions(
                    add_line_numbers_to_results([r.to_dict() for r in results])
                    if line_numbers
                    else results,
                    query,
                    suggestions,
                ),
            )
        elif output_csv:
            click.echo(
                format_results_csv(
                    add_line_numbers_to_results([r.to_dict() for r in results])
                    if line_numbers
                    else results,
                    per_chunk=per_chunk,
                ),
            )
            _print_dym_stderr(suggestions, quiet=quiet)
        elif output_md:
            click.echo(
                format_results_md(
                    add_line_numbers_to_results([r.to_dict() for r in results])
                    if line_numbers
                    else results,
                    query,
                    per_chunk=per_chunk,
                ),
            )
            _print_dym_stderr(suggestions, quiet=quiet)
        elif output_xml:
            click.echo(
                format_results_xml(
                    add_line_numbers_to_results([r.to_dict() for r in results])
                    if line_numbers
                    else results,
                    query,
                    per_chunk=per_chunk,
                ),
            )
            _print_dym_stderr(suggestions, quiet=quiet)
        else:
            # Rich table output
            if not results:
                if not quiet:
                    console.print("[yellow]No results found.[/yellow]")
                    _print_dym_stdout(suggestions)
                return

            table = Table(title=f'Hybrid Search Results: "{escape(query)}"')
            table.add_column("#", style="cyan", justify="right")
            table.add_column("Score", style="green", justify="right")
            table.add_column("Title", style="yellow")
            if per_chunk:
                # D-03: per-chunk pages must expose path#sequence; the
                # default layout has no path column, so one chunk cell is
                # added in this mode only. The cell keeps the sequence on an
                # 80-column terminal (G-19-1).
                table.add_column("Chunk", **_chunk_column(results))
            table.add_column("Collection", style="blue")
            table.add_column("Snippet", style="white")
            if line_numbers and any(getattr(r, "content", None) for r in results):
                table.add_column("Content", style="white")

            for r in results:
                row = [
                    str(r.rank),
                    f"{r.score:.4f}",
                    _title_cell(r),
                ]
                if per_chunk:
                    row.append(_chunk_cell(r))
                row.extend([escape(r.collection_name), escape(_display_snippet(r))])
                if line_numbers and (content := getattr(r, "content", None)):
                    content = prepend_line_numbers(content)
                    if len(content) > _CONTENT_MAX_LEN:
                        content = content[:_CONTENT_MAX_LEN] + "..."
                    row.append(escape(content))
                table.add_row(*row)

            console.print(table)

            if explain:
                for r in results:
                    scores_str = ", ".join(
                        f"{k}={v:.4f}" for k, v in r.scores.items() if v is not None
                    )
                    if scores_str:
                        console.print(f"[dim]{escape(r.title)}: {scores_str}[/dim]")

        # D-13: one stderr remedy hint after the results; -q suppresses it.
        _warn_stale_results(results, quiet=quiet)
