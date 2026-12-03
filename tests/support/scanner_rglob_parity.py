"""Standard-library-only recursive-glob parity oracle for ``FileScanner``.

Run directly under any bare interpreter that has the standard library:

    python3.11 tests/support/scanner_rglob_parity.py
    python3.12 tests/support/scanner_rglob_parity.py
    python3.13 tests/support/scanner_rglob_parity.py

The scanner module is loaded in isolation with stub ``sif`` packages, so the
oracle needs none of the project's dependencies. The fixture tree covers
plain and hidden files, a directory whose name matches the file pattern,
nested and empty directories, and symlinks (a directory link, a file link, a
broken link, and a link loop).

``STABLE_PATTERNS`` are patterns whose membership is identical on Python
3.11, 3.12 and 3.13; for them the recursive glob filtered by ``is_file()``
is the oracle. ``RULE_PATTERNS`` are patterns whose recursive-glob behavior
differs between versions; for them the documented rule is the oracle (an
implicit leading ``**``, ``**`` matches zero or more components, and ``**``
never traverses a symlinked directory).
"""

from __future__ import annotations

import fnmatch
import importlib.util
import os
import sys
import tempfile
import types
from pathlib import Path


STABLE_PATTERNS: tuple[str, ...] = (
    "**/*.md",
    "*.md",
    "*.MD",
    "**/*",
    "*",
    "sub1/*.md",
    "**/sub1/*.md",
    "**/deep/*.md",
    "*/*.md",
    "*/*/*.md",
    "**/*.md/",
    "*.md/",
    "sub1/",
    "a.md/",
    "?.md",
    "**/[ab]*.md",
    ".hidden.md",
    "**/.hidden.md",
    "**/*.m[a-d]",
    "empty_dir",
    "**/empty_dir",
    "sub1/deep",
    "**/*.txt",
    "linkdir/*.md",
    "**/link.md",
    "**/linkdir",
    "README",
    "**/note[[]1].md",
    "./a.md",
    "**/**/a.md",
    "axxb/*.md",
)

RULE_PATTERNS: tuple[str, ...] = (
    "**",
    "**/**",
    "sub1/**",
    "sub2/**",
    "**/linkdir/**",
    "a**b/*.md",
    "",
    ".",
    "../*.md",
    "sub1/../a.md",
)

_ORACLE_RULE_PATTERNS = ("**", "**/**", "sub1/**", "sub2/**", "**/linkdir/**")

_FILES: tuple[str, ...] = (
    "a.md",
    "b.txt",
    ".hidden.md",
    ".md",
    "x.MD",
    "q.md",
    "name with space.md",
    "unîcode-ñ.md",
    "dir.md/inside.md",
    "sub1/s1.md",
    "sub1/z.txt",
    "sub1/README",
    "sub1/note[1].md",
    "sub1/deep/d.md",
    "sub1/deep/dd/deeper.md",
    "sub2/s2.md",
    "sub2/more.md",
    "axxb/in.md",
)


def build_tree(root: Path) -> None:
    """Create the parity fixture tree below ``root``.

    Symlinks that the host refuses to create (Windows without symlink
    rights) are skipped one at a time.
    """
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for relative in _FILES:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("fixture", encoding="utf-8")
    (root / "empty_dir").mkdir(exist_ok=True)
    _symlink(root / "linkdir", root / "sub2", target_is_directory=True)
    _symlink(root / "link.md", root / "a.md", target_is_directory=False)
    _symlink(root / "broken.md", root / "missing-target", target_is_directory=False)
    _symlink(root / "sub1" / "deep" / "cycle", root / "sub1" / "deep", target_is_directory=True)


def _symlink(link: Path, target: Path, *, target_is_directory: bool) -> None:
    """Create one symlink, skipping it when the host forbids symlinks."""
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except OSError:
        return


def rglob_files(root: Path, pattern: str) -> list[Path]:
    """The oracle list: recursive glob filtered by ``is_file()``."""
    resolved = Path(root).resolve()
    return [path for path in resolved.rglob(pattern) if path.is_file()]


def preorder_entries(root: Path) -> list[Path]:
    """The reference listing: directory-level pre-order, symlinks entered once.

    A directory's own entries come in listing order, then its subdirectories
    in listing order. Symlinked directories are entered too; the only loop
    guard is never descending into a symlink whose resolved path is already
    an ancestor of the current path (the fixture's ``cycle`` loop).
    """
    resolved = Path(root).resolve()
    entries: list[Path] = []
    _collect_entries(resolved, frozenset({resolved}), entries)
    return entries


def _collect_entries(
    directory: Path,
    ancestors: frozenset[Path],
    entries: list[Path],
) -> None:
    """Append one directory's entries in pre-order (helper for the reference)."""
    try:
        with os.scandir(directory) as iterator:
            listed = list(iterator)
    except OSError:
        return
    subdirs: list[tuple[Path, bool]] = []
    for entry in listed:
        path = Path(entry.path)
        entries.append(path)
        try:
            is_symlink = entry.is_symlink()
            is_dir = entry.is_dir()
        except OSError:
            continue
        if is_dir:
            subdirs.append((path, is_symlink))
    for path, is_symlink in subdirs:
        if not is_symlink:
            _collect_entries(path, ancestors | {path.resolve()}, entries)
            continue
        resolved = path.resolve()
        if resolved in ancestors:
            continue
        _collect_entries(path, ancestors | {resolved}, entries)


def compare(scanner: types.ModuleType, root: Path) -> list[str]:
    """Run every pattern of both groups on the built tree; empty means parity."""
    root = Path(root).resolve()
    reference = preorder_entries(root)
    failures: list[str] = []
    for pattern in STABLE_PATTERNS:
        oracle = rglob_files(root, pattern)
        got = _scan_files(scanner, root, pattern)
        failures.extend(_membership_failures(pattern, got, oracle, root))
        failures.extend(_order_failures(root, pattern, got, oracle, reference))
        failures.extend(_exact_list_failures(root, pattern, got, oracle))
    for pattern in RULE_PATTERNS:
        expected = _rule_expectation(root, pattern)
        got = _scan_files(scanner, root, pattern)
        failures.extend(_membership_failures(pattern, got, expected, root))
        if sys.version_info >= (3, 13) and pattern in _ORACLE_RULE_PATTERNS:
            oracle = rglob_files(root, pattern)
            failures.extend(_membership_failures(f"{pattern} [>=3.13 oracle]", got, oracle, root))
    return failures


def _scan_files(scanner: types.ModuleType, root: Path, pattern: str) -> list[Path]:
    """Run the scanner under test with no per-collection ignore patterns."""
    result = scanner.FileScanner().scan(root, pattern=pattern, ignore_patterns=[])
    return list(result.files)


def _rel(path: Path, root: Path) -> str:
    """Render one path as a root-relative POSIX string (no symlink resolution)."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _membership_failures(
    label: str,
    got: list[Path],
    expected: list[Path],
    root: Path,
) -> list[str]:
    """Return one failure line when the scanned membership set differs."""
    got_set = {_rel(path, root) for path in got}
    expected_set = {_rel(path, root) for path in expected}
    if got_set == expected_set:
        return []
    missing = sorted(expected_set - got_set)
    extra = sorted(got_set - expected_set)
    return [f"{label!r}: membership mismatch (missing={missing!r}, extra={extra!r})"]


def _order_failures(
    root: Path,
    pattern: str,
    got: list[Path],
    oracle: list[Path],
    reference: list[Path],
) -> list[str]:
    """Return one failure line when the pinned pre-order differs."""
    member_rels = {_rel(path, root) for path in oracle}
    pinned = [_rel(path, root) for path in reference if _rel(path, root) in member_rels]
    pinned_set = set(pinned)
    restricted = [_rel(path, root) for path in got if _rel(path, root) in pinned_set]
    if restricted == pinned:
        return []
    return [f"{pattern!r}: order mismatch (expected {pinned!r}, got {restricted!r})"]


def _exact_list_failures(
    root: Path,
    pattern: str,
    got: list[Path],
    oracle: list[Path],
) -> list[str]:
    """3.11 only: the full list must equal the recursive glob's list exactly."""
    if sys.version_info >= (3, 12) or not _non_final_all_recursive(pattern):
        return []
    got_rels = [_rel(path, root) for path in got]
    oracle_rels = [_rel(path, root) for path in oracle]
    if got_rels == oracle_rels:
        return []
    return [f"{pattern!r}: 3.11 exact-order mismatch (expected {oracle_rels!r}, got {got_rels!r})"]


def _non_final_all_recursive(pattern: str) -> bool:
    """True when every non-final component is ``**`` (the pinned-order family)."""
    components = [part for part in pattern.split("/") if part and part != "."]
    return bool(components) and all(part == "**" for part in components[:-1])


def _real_dir_files(root: Path) -> list[Path]:
    """Every regular file found by listing real (non-symlinked) directories only.

    ``root`` is used lexically (never resolved) so a symlinked start directory
    keeps its own path in the returned entries.
    """
    resolved = Path(root)
    files: list[Path] = []
    stack = [resolved]
    while stack:
        directory = stack.pop()
        try:
            with os.scandir(directory) as iterator:
                listed = list(iterator)
        except OSError:
            continue
        subdirs: list[Path] = []
        for entry in listed:
            try:
                is_symlink = entry.is_symlink()
                is_dir = entry.is_dir()
                is_file = entry.is_file()
            except OSError:
                continue
            if is_dir and not is_symlink:
                subdirs.append(Path(entry.path))
            elif is_file:
                files.append(Path(entry.path))
        stack.extend(reversed(subdirs))
    return files


def _rule_expectation(root: Path, pattern: str) -> list[Path]:
    """Derive the documented-rule membership for one rule pattern."""
    real_files = _real_dir_files(root)
    if pattern in ("**", "**/**"):
        expected = real_files
    elif pattern == "sub1/**":
        expected = [path for path in real_files if path.is_relative_to(root / "sub1")]
    elif pattern == "sub2/**":
        expected = [path for path in real_files if path.is_relative_to(root / "sub2")]
    elif pattern == "**/linkdir/**":
        linkdir = root / "linkdir"
        expected = _real_dir_files(linkdir) if linkdir.is_symlink() else []
    elif pattern == "a**b/*.md":
        expected = [
            path
            for path in real_files
            if fnmatch.fnmatch(path.parent.name, "a*b") and fnmatch.fnmatch(path.name, "*.md")
        ]
    else:
        expected = []
    return expected


def _install_stubs() -> None:
    """Install empty ``sif`` packages plus a settings stub for the isolation load."""
    sif = types.ModuleType("sif")
    sif.__path__ = []  # type: ignore[attr-defined]
    indexing = types.ModuleType("sif.indexing")
    indexing.__path__ = []  # type: ignore[attr-defined]
    config = types.ModuleType("sif.config")
    config.__path__ = []  # type: ignore[attr-defined]
    settings = types.ModuleType("sif.config.settings")

    class _Settings:
        def __init__(self) -> None:
            self.watch_ignore_patterns: list[str] = []

    def _get_settings() -> _Settings:
        return _Settings()

    settings.get_settings = _get_settings  # type: ignore[attr-defined]
    sys.modules["sif"] = sif
    sys.modules["sif.indexing"] = indexing
    sys.modules["sif.config"] = config
    sys.modules["sif.config.settings"] = settings


def _load_scanner_module(scanner_path: Path) -> types.ModuleType:
    """Load ``scanner.py`` in isolation under the stub packages."""
    _install_stubs()
    spec = importlib.util.spec_from_file_location("scanner_under_test", scanner_path)
    if spec is None or spec.loader is None:  # pragma: no cover - defensive
        raise RuntimeError(f"Could not load {scanner_path}")
    module = importlib.util.module_from_spec(spec)
    # dataclasses resolve their annotations through sys.modules[cls.__module__].
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    """Build the fixture, compare against the oracle, and report the outcome."""
    scanner_path = Path(__file__).resolve().parents[2] / "src" / "sif" / "indexing" / "scanner.py"
    scanner = _load_scanner_module(scanner_path)
    with tempfile.TemporaryDirectory(prefix="scanner-parity-") as directory:
        root = Path(directory) / "tree"
        build_tree(root)
        failures = compare(scanner, root)
    if failures:
        sys.stdout.write("\n".join(failures) + "\n")
        return 1
    sys.stdout.write(f"parity OK {sys.version.split()[0]}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
