"""File scanning utilities."""

from __future__ import annotations

import errno
import fnmatch
import sys
from dataclasses import dataclass, field
from os import scandir
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from os import DirEntry


# pathlib's ignored OSErrors: a vanished or looping entry is a non-match, not
# a traversal failure (Path.is_dir / Path.is_file use the same set).
_IGNORED_ERRNOS = frozenset({errno.ENOENT, errno.ENOTDIR, errno.EBADF, errno.ELOOP})
_IGNORED_WINERRORS = frozenset({21, 123, 1921})


@dataclass
class ScanResult:
    """Result of scanning a directory.

    ``unreadable_dirs`` lists, in discovery order, every directory whose
    listing raised ``OSError`` (``PermissionError`` included) during the walk.
    Such a directory contributes no files beneath it and is never silently
    dropped: the removal sweep and the drift walk read this list so an
    incomplete scan can never masquerade as "every file was deleted". A fully
    readable tree yields an empty list.
    """

    files: list[Path] = field(default_factory=list)
    scanned_dirs: set[Path] = field(default_factory=set)
    file_count: int = 0
    unreadable_dirs: list[Path] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Initialize file_count from files list."""
        self.file_count = len(self.files)


@dataclass(frozen=True)
class _CompiledPattern:
    """One glob pattern compiled for the explicit walk's membership rule."""

    components: tuple[str, ...]
    fast: bool
    matches_nothing: bool = False

    @property
    def last_component(self) -> str | None:
        """The final pattern component, or ``None`` when nothing can match."""
        if self.matches_nothing or not self.components:
            return None
        return self.components[-1]

    @property
    def explicit_intermediate_count(self) -> int:
        """Count of non-``**`` components before the last (the symlink-hop bound)."""
        return sum(1 for component in self.components[:-1] if component != "**")

    def matches(
        self,
        directory_rel: tuple[str, ...],
        name: str,
        symlink_index: int | None,
    ) -> bool:
        """The documented glob rule for one entry (``**`` matches zero or more)."""
        if self.matches_nothing:
            return False
        if self.fast:
            last = self.last_component
            return last is not None and fnmatch.fnmatch(name, last)
        return _matches_components(self.components, (*directory_rel, name), symlink_index)


@dataclass
class _WalkFrame:
    """One pending directory in the explicit single-pass traversal."""

    directory: Path
    rel: tuple[str, ...]
    symlink_index: int | None
    symlink_count: int


def _is_ignored_oserror(exc: OSError) -> bool:
    """True for the OSErrors pathlib's stat helpers silently ignore."""
    if exc.errno in _IGNORED_ERRNOS:
        return True
    return getattr(exc, "winerror", None) in _IGNORED_WINERRORS


def _record_unreadable(result: ScanResult, path: Path) -> None:
    """Append one unreadable directory once, preserving discovery order."""
    if path not in result.unreadable_dirs:
        result.unreadable_dirs.append(path)


def _compile_pattern(pattern: str) -> _CompiledPattern:
    """Compile a relative glob pattern; absolute patterns raise like rglob."""
    pure = PureWindowsPath(pattern) if sys.platform == "win32" else PurePosixPath(pattern)
    if pure.drive or pure.root:
        raise NotImplementedError("Non-relative patterns are unsupported")

    normalized = pattern
    if sys.platform == "win32":
        normalized = normalized.replace("\\", "/")
    components = tuple(part for part in normalized.split("/") if part and part != ".")
    # A trailing separator (or an empty/. pattern) selects directories only:
    # no file can match, but the walk still runs so unreadable directories are
    # still reported.
    if normalized.endswith("/") or not components:
        return _CompiledPattern(components, fast=True, matches_nothing=True)
    fast = all(component == "**" for component in components[:-1])
    return _CompiledPattern(components, fast=fast)


def _matches_components(
    pattern_components: tuple[str, ...],
    path_components: tuple[str, ...],
    symlink_index: int | None,
) -> bool:
    """Evaluate the documented rule as a table over (pattern, path) components.

    An implicit leading ``**`` is prepended; every component consumes exactly
    one path component matched with ``fnmatch``. A ``**`` consumes zero or
    more, but it never traverses a symlinked directory: it may only consume a
    component before the earliest symlinked one on the current path, or the
    entry's own last component (a name match, not a traversal).
    """
    patterns = ("**", *pattern_components)
    last_path = len(path_components) - 1
    next_row = [False] * (last_path + 2)
    next_row[last_path + 1] = True
    for pattern_index in range(len(patterns) - 1, -1, -1):
        component = patterns[pattern_index]
        row = [False] * (last_path + 2)
        if component == "**":
            # Filled from the highest path index downward: entry j depends on
            # entry j+1 of the SAME row.
            row[last_path + 1] = next_row[last_path + 1]
            for path_index in range(last_path, -1, -1):
                can_consume = (
                    path_index == last_path or symlink_index is None or path_index < symlink_index
                )
                row[path_index] = next_row[path_index] or (can_consume and row[path_index + 1])
        else:
            for path_index in range(last_path + 1):
                row[path_index] = (
                    fnmatch.fnmatch(path_components[path_index], component)
                    and next_row[path_index + 1]
                )
        next_row = row
    return next_row[0]


class FileScanner:
    """Scanner for finding files matching patterns."""

    DEFAULT_IGNORE_PATTERNS = (
        "node_modules",
        ".git",
        ".svn",
        ".hg",
        "__pycache__",
        ".pytest_cache",
        ".tox",
        ".venv",
        "venv",
        "env",
        ".env",
        "dist",
        "build",
        "*.egg-info",
        ".DS_Store",
        "Thumbs.db",
        "*.swp",
        "*.swo",
        "*~",
        ".idea",
        ".vscode",
        # Editor/atomic-save temp noise (D-08): macOS .sb-* sidecars, Vim's
        # 4913 buffer-housekeeping file, Emacs .# lock files, and generic
        # .tmp scratch. Shared by scan and watch so live events can never
        # index what a scan would skip.
        "*.sb-*",
        "4913",
        ".#*",
        "*.tmp",
    )

    def __init__(self) -> None:
        """Initialize the file scanner."""

    @staticmethod
    def matches(
        root_path: Path,
        file_path: Path,
        pattern: str = "**/*.md",
        ignore_patterns: list[str] | None = None,
    ) -> bool:
        """Shared scan/watch membership predicate (D-07).

        True exactly when ``file_path`` would appear in ``scan(root_path)``
        output: under the resolved root, matching ``pattern`` with rglob
        semantics (a ``**/`` prefix also matches zero directories), and not
        ignored by the combined default + settings + per-call ignore list.
        Watch-side event filtering consumes this same predicate so live
        events can never index what a scan would skip.

        Args:
            root_path: Collection root directory
            file_path: Candidate file path
            pattern: Glob pattern to match (rglob semantics)
            ignore_patterns: Per-collection ignore patterns

        Returns:
            True if the path is indexable under this root and pattern
        """
        root = Path(root_path).resolve()
        candidate = Path(file_path).resolve()
        if not candidate.is_relative_to(root):
            return False

        rel_path = str(candidate.relative_to(root))
        # rglob semantics: "**/p" also matches zero directories, so a
        # root-level file matches "**/*.md" exactly as rglob would.
        pattern_forms = [pattern]
        if pattern.startswith("**/"):
            pattern_forms.append(pattern[3:])
        if not any(fnmatch.fnmatch(rel_path, form) for form in pattern_forms):
            return False

        all_ignore_patterns = FileScanner._combined_ignore_patterns(ignore_patterns)
        return not FileScanner._should_ignore(candidate, root, all_ignore_patterns)

    def scan(
        self,
        root_path: Path,
        pattern: str = "**/*.md",
        ignore_patterns: list[str] | None = None,
    ) -> ScanResult:
        """Scan a directory for files matching a pattern.

        The walk lists each directory exactly once and never raises for a
        filesystem error: an unlistable directory is reported in
        ``ScanResult.unreadable_dirs`` (the readable part of the tree is still
        returned), matching entries of any type are candidates for the
        existing ``is_file()`` filter, and symlinked directories are entered
        only through explicit pattern components.

        Args:
            root_path: Root directory to scan
            pattern: Glob pattern to match files
            ignore_patterns: Patterns to ignore

        Returns:
            Scan result with matching files and unreadable directories
        """
        root_path = Path(root_path).resolve()

        # Combine default, settings-global, and custom ignore patterns so the
        # scan and the watch predicate share one list by construction (D-07).
        all_ignore_patterns = self._combined_ignore_patterns(ignore_patterns)

        result = ScanResult()
        result.scanned_dirs.add(root_path)
        compiled = _compile_pattern(pattern)
        self._walk(root_path, compiled, result)

        result.files = [
            file_path
            for file_path in result.files
            if file_path.is_file()
            and not self._should_ignore(file_path, root_path, all_ignore_patterns)
        ]
        result.file_count = len(result.files)
        return result

    def _walk(self, root: Path, compiled: _CompiledPattern, result: ScanResult) -> None:
        """List each directory exactly once, in directory-level pre-order."""
        stack: list[_WalkFrame] = [_WalkFrame(root, (), None, 0)]
        while stack:
            frame = stack.pop()
            try:
                with scandir(frame.directory) as iterator:
                    entries = list(iterator)
            except OSError:
                _record_unreadable(result, frame.directory)
                continue
            if compiled.fast:
                children = self._visit_fast(frame, entries, compiled, result)
            else:
                children = self._visit_general(frame, entries, compiled, result)
            stack.extend(reversed(children))

    def _visit_fast(
        self,
        frame: _WalkFrame,
        entries: list[DirEntry[str]],
        compiled: _CompiledPattern,
        result: ScanResult,
    ) -> list[_WalkFrame]:
        """Visit one directory of the ``**``-prefixed family (no allocation per entry)."""
        subdirs: list[_WalkFrame] = []
        last = compiled.last_component
        for entry in entries:
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
            except OSError as exc:
                if not _is_ignored_oserror(exc):
                    _record_unreadable(result, Path(entry.path))
                    continue
                is_dir = False
            if is_dir:
                subdirs.append(
                    _WalkFrame(
                        Path(entry.path), frame.rel, frame.symlink_index, frame.symlink_count
                    )
                )
            elif last is not None and fnmatch.fnmatch(entry.name, last):
                result.files.append(Path(entry.path))
        return subdirs

    def _visit_general(
        self,
        frame: _WalkFrame,
        entries: list[DirEntry[str]],
        compiled: _CompiledPattern,
        result: ScanResult,
    ) -> list[_WalkFrame]:
        """Visit one directory of a pattern with explicit intermediate components."""
        subdirs: list[_WalkFrame] = []
        for entry in entries:
            try:
                is_symlink = entry.is_symlink()
                is_dir = entry.is_dir(follow_symlinks=is_symlink)
            except OSError as exc:
                if not _is_ignored_oserror(exc):
                    _record_unreadable(result, Path(entry.path))
                    continue
                is_symlink = False
                is_dir = False
            if is_dir:
                # Each symlinked-directory hop needs its own explicit pattern
                # component; this bound also terminates symlink loops.
                if not is_symlink or frame.symlink_count < compiled.explicit_intermediate_count:
                    subdirs.append(self._child_frame(frame, entry, is_symlink))
                continue
            if compiled.matches(frame.rel, entry.name, frame.symlink_index):
                result.files.append(Path(entry.path))
        return subdirs

    @staticmethod
    def _child_frame(frame: _WalkFrame, entry: DirEntry[str], is_symlink: bool) -> _WalkFrame:
        """Build the traversal frame for one subdirectory entry."""
        rel = (*frame.rel, entry.name)
        if not is_symlink:
            return _WalkFrame(Path(entry.path), rel, frame.symlink_index, frame.symlink_count)
        # Keep the EARLIEST symlinked directory's index: resetting it to this
        # one would let a ``**`` consume the earlier symlink component.
        symlink_index = frame.symlink_index if frame.symlink_index is not None else len(frame.rel)
        return _WalkFrame(Path(entry.path), rel, symlink_index, frame.symlink_count + 1)

    @staticmethod
    def _combined_ignore_patterns(ignore_patterns: list[str] | None) -> list[str]:
        """Assemble the one ignore list shared by scan() and matches() (D-07/A4).

        The ``watch_ignore_patterns`` setting extends the SHARED predicate —
        it affects scan and watch alike, so the two can never diverge.
        """
        from sif.config.settings import get_settings  # noqa: PLC0415

        combined = list(FileScanner.DEFAULT_IGNORE_PATTERNS)
        combined.extend(get_settings().watch_ignore_patterns)
        if ignore_patterns:
            combined.extend(ignore_patterns)
        return combined

    @staticmethod
    def _should_ignore(
        file_path: Path,
        root_path: Path,
        ignore_patterns: list[str],
    ) -> bool:
        """Check if a file should be ignored.

        Args:
            file_path: Path to check
            root_path: Root directory
            ignore_patterns: Patterns to ignore

        Returns:
            True if file should be ignored
        """
        # Get relative path from root
        try:
            rel_path = file_path.relative_to(root_path)
        except ValueError:
            return False

        # Check each part of the path against ignore patterns
        for part in rel_path.parts:
            for pattern in ignore_patterns:
                if fnmatch.fnmatch(part, pattern):
                    return True
                if fnmatch.fnmatch(str(rel_path), pattern):
                    return True

        # Check filename
        return any(fnmatch.fnmatch(file_path.name, pattern) for pattern in ignore_patterns)

    def get_stats(self, scan_result: ScanResult) -> dict:
        """Get statistics about a scan result.

        Args:
            scan_result: Scan result

        Returns:
            Statistics dictionary
        """
        total_size = sum(f.stat().st_size for f in scan_result.files if f.exists())

        # Count by extension
        extensions = {}
        for f in scan_result.files:
            ext = f.suffix.lower() or "(no extension)"
            extensions[ext] = extensions.get(ext, 0) + 1

        return {
            "file_count": scan_result.file_count,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "extensions": extensions,
        }
