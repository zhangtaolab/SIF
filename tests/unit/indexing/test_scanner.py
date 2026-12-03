"""Real temporary-tree behavior tests for recursive file scanning."""

from __future__ import annotations

import errno
import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from sif.indexing import scanner as scanner_module
from sif.indexing.scanner import FileScanner, ScanResult
from tests.support.scanner_rglob_parity import build_tree, compare


class TestFileScanner:
    """Discovery, ignores, and statistics operate only beneath tmp_path."""

    def test_scan_finds_nested_matching_files_and_skips_ignores_and_directories(
        self, tmp_path: Path
    ) -> None:
        """Only real matching files outside ignored path components are returned."""
        notes = tmp_path / "notes"
        nested = notes / "nested"
        nested.mkdir(parents=True)
        included = notes / "root.md"
        nested_included = nested / "entry.md"
        included.write_text("root", encoding="utf-8")
        nested_included.write_text("nested", encoding="utf-8")
        (notes / "not-markdown.txt").write_text("other", encoding="utf-8")
        (nested / "draft.skip").write_text("custom ignore", encoding="utf-8")
        (nested / "also.md").write_text("custom ignore", encoding="utf-8")

        git = notes / ".git"
        git.mkdir()
        (git / "hidden.md").write_text("ignored", encoding="utf-8")
        (notes / "directory.md").mkdir()

        result = FileScanner().scan(notes, ignore_patterns=["*.skip", "also.md"])

        assert set(result.files) == {included, nested_included}
        assert result.file_count == 2
        assert result.scanned_dirs == {notes.resolve()}
        assert all(path.is_relative_to(tmp_path) for path in result.files)

    def test_scan_empty_result_uses_independent_default_collections(self, tmp_path: Path) -> None:
        """Default result values are empty and are not shared between instances."""
        first = ScanResult()
        second = ScanResult()

        first.files.append(tmp_path / "only-first.md")
        first.scanned_dirs.add(tmp_path)

        assert first.file_count == 0
        assert second.files == []
        assert second.scanned_dirs == set()
        assert second.file_count == 0

        result = FileScanner().scan(tmp_path)
        assert result.files == []
        assert result.file_count == 0
        assert result.scanned_dirs == {tmp_path.resolve()}

    def test_outside_root_path_is_not_ignored(self, tmp_path: Path) -> None:
        """The direct outside-root contract returns False rather than raising."""
        root = tmp_path / "root"
        root.mkdir()
        outside = tmp_path / "outside.md"
        outside.write_text("outside", encoding="utf-8")

        assert FileScanner()._should_ignore(outside, root, ["*.md"]) is False

    def test_full_relative_path_glob_ignores_nested_match(self, tmp_path: Path) -> None:
        """A pattern matching the entire relative path ignores that nested file."""
        root = tmp_path / "root"
        nested = root / "private"
        nested.mkdir(parents=True)
        hidden = nested / "entry.md"
        hidden.write_text("hidden", encoding="utf-8")

        assert FileScanner()._should_ignore(hidden, root, ["private/*.md"]) is True

    def test_get_stats_aggregates_extensions_and_existing_file_sizes(self, tmp_path: Path) -> None:
        """Missing files do not contribute bytes; extension counts retain scan entries."""
        markdown = tmp_path / "note.MD"
        plain = tmp_path / "note.txt"
        extensionless = tmp_path / "README"
        removed = tmp_path / "removed.md"
        for path, content in [(markdown, "你好"), (plain, "abc"), (extensionless, "12345")]:
            path.write_text(content, encoding="utf-8")
        removed.write_text("gone", encoding="utf-8")
        expected_size = sum(path.stat().st_size for path in (markdown, plain, extensionless))
        removed.unlink()
        result = ScanResult(files=[markdown, plain, extensionless, removed])

        stats = FileScanner().get_stats(result)

        assert result.file_count == 4
        assert stats == {
            "file_count": 4,
            "total_size_bytes": expected_size,
            "total_size_mb": round(expected_size / (1024 * 1024), 2),
            "extensions": {".md": 2, ".txt": 1, "(no extension)": 1},
        }


class TestSharedPredicate:
    """LIVE-04 parity: scan() membership equals matches() truth (D-07/D-08)."""

    def test_default_ignore_patterns_include_editor_noise(self) -> None:
        """D-08: the four editor-noise patterns live in the shared list."""
        patterns = FileScanner.DEFAULT_IGNORE_PATTERNS
        for required in ("*.sb-*", "4913", ".#*", "*.tmp"):
            assert required in patterns

    def test_scan_membership_equals_matches_over_parametrized_tree(self, tmp_path: Path) -> None:
        """set(scan().files) == {p in tree if matches(...)}, incl. root-level files."""
        root = tmp_path / "notes"
        sub = root / "sub"
        nested_ignored = root / "node_modules"
        sub.mkdir(parents=True)
        nested_ignored.mkdir()
        files = {
            root / "note.md": "root-level file (zero-dir **/ case)",
            sub / "note2.md": "nested file",
            nested_ignored / "x.md": "file under an ignored directory",
            root / "a.md.sb-ABCD": "atomic-save temp",
            root / "4913": "vim housekeeping",
            root / ".#b.md": "emacs lock (matches *.md!)",
            root / "c.tmp": "tmp scratch",
            root / "d.swp": "swap",
            root / "e~": "backup suffix",
        }
        for path, content in files.items():
            path.write_text(content, encoding="utf-8")

        scanner = FileScanner()
        scan_result = scanner.scan(root)
        matches_truth = {p for p in files if scanner.matches(root, p)}

        assert set(scan_result.files) == matches_truth
        assert matches_truth == {root / "note.md", sub / "note2.md"}

    def test_watch_ignore_patterns_setting_extends_both_scan_and_matches(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        """A4: the settings field extends the SHARED predicate — no scan/watch drift."""
        import os

        from sif.config.settings import Settings

        for key in [k for k in os.environ if k.startswith("SIF_")]:
            monkeypatch.delenv(key, raising=False)
        fake = Settings(watch_ignore_patterns=["secret/**"])
        monkeypatch.setattr("sif.config.settings.get_settings", lambda: fake)

        root = tmp_path / "notes"
        secret = root / "secret"
        secret.mkdir(parents=True)
        keep = root / "keep.md"
        hidden = secret / "under.md"
        keep.write_text("kept", encoding="utf-8")
        hidden.write_text("hidden", encoding="utf-8")

        scanner = FileScanner()
        assert set(scanner.scan(root).files) == {keep}
        assert scanner.matches(root, hidden) is False
        assert scanner.matches(root, keep) is True


class _ExplodingEntry:
    """A directory entry whose stat calls always raise the given OSError."""

    def __init__(self, path: Path, error: OSError) -> None:
        self.path = str(path)
        self.name = path.name
        self._error = error

    def is_dir(self, *, follow_symlinks: bool = True) -> bool:  # noqa: ARG002
        """Always fail like a permission-denied stat."""
        raise self._error

    def is_symlink(self) -> bool:
        """Always fail like a permission-denied stat."""
        raise self._error


class _FakeScandir:
    """Minimal scandir iterator double: a context manager over fixed entries."""

    def __init__(self, entries: list[_ExplodingEntry]) -> None:
        self._entries = entries

    def __enter__(self) -> Iterator[_ExplodingEntry]:
        """Yield an iterator over the fixed entries."""
        return iter(self._entries)

    def __exit__(self, *exc_info: object) -> bool:
        """Close without suppressing exceptions."""
        return False


def _patch_scandir_errors(
    monkeypatch: pytest.MonkeyPatch,
    failing: dict[Path, OSError],
) -> None:
    """Patch the scanner's ``scandir`` name to raise for the given directories."""
    real_scandir = os.scandir

    def fake_scandir(directory: os.PathLike[str] | str) -> object:
        path = Path(directory)
        if path in failing:
            raise failing[path]
        return real_scandir(directory)

    monkeypatch.setattr("sif.indexing.scanner.scandir", fake_scandir)


class TestUnreadableAwareScan:
    """An unlistable directory is data, never a silent gap or a raised error."""

    def test_unreadable_subdirectory_is_counted_and_readable_files_still_returned(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """PermissionError on one subdirectory keeps the rest of the tree."""
        root = (tmp_path / "tree").resolve()
        locked = root / "locked"
        locked.mkdir(parents=True)
        (locked / "inside.md").write_text("hidden", encoding="utf-8")
        visible = root / "visible.md"
        visible.write_text("visible", encoding="utf-8")
        _patch_scandir_errors(monkeypatch, {locked: PermissionError(errno.EACCES, "denied")})

        result = FileScanner().scan(root)

        assert result.files == [visible]
        assert result.unreadable_dirs == [locked]
        assert result.scanned_dirs == {root}

    def test_unreadable_root_is_counted_and_yields_no_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An unreadable root yields zero files but names the root as unreadable."""
        root = (tmp_path / "tree").resolve()
        root.mkdir()
        (root / "a.md").write_text("body", encoding="utf-8")
        _patch_scandir_errors(monkeypatch, {root: PermissionError(errno.EACCES, "denied")})

        result = FileScanner().scan(root)

        assert result.files == []
        assert result.unreadable_dirs == [root]
        assert result.scanned_dirs == {root}

    def test_non_permission_oserror_during_traversal_is_counted_not_raised(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A generic OSError (EIO) is recorded instead of escaping the scan."""
        root = (tmp_path / "tree").resolve()
        locked = root / "locked"
        locked.mkdir(parents=True)
        (locked / "hidden.md").write_text("hidden", encoding="utf-8")
        visible = root / "visible.md"
        visible.write_text("visible", encoding="utf-8")
        _patch_scandir_errors(monkeypatch, {locked: OSError(errno.EIO, "I/O error")})

        result = FileScanner().scan(root)

        assert result.files == [visible]
        assert result.unreadable_dirs == [locked]

    def test_entry_stat_oserror_is_counted_and_entry_skipped(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A non-ignored OSError from entry stat calls records the entry and skips it."""
        root = (tmp_path / "tree").resolve()
        root.mkdir()
        ghost = root / "ghost.md"
        error = OSError(errno.EACCES, "denied")
        real_scandir = os.scandir

        def fake_scandir(directory: os.PathLike[str] | str) -> object:
            if Path(directory) == root:
                return _FakeScandir([_ExplodingEntry(ghost, error)])
            return real_scandir(directory)

        monkeypatch.setattr("sif.indexing.scanner.scandir", fake_scandir)

        result = FileScanner().scan(root)

        assert result.files == []
        assert result.unreadable_dirs == [ghost]

    def test_scan_lists_each_real_directory_exactly_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Default pattern: one scandir call per real directory (symlinks excluded)."""
        root = (tmp_path / "tree").resolve()
        build_tree(root)
        real_scandir = os.scandir
        calls: list[Path] = []

        def counting_scandir(directory: os.PathLike[str] | str) -> object:
            calls.append(Path(directory))
            return real_scandir(directory)

        monkeypatch.setattr("sif.indexing.scanner.scandir", counting_scandir)

        result = FileScanner().scan(root, ignore_patterns=[])

        expected_dirs = {Path(directory) for directory, _dirnames, _filenames in os.walk(root)}
        assert len(calls) == len(expected_dirs)
        assert set(calls) == expected_dirs
        assert result.unreadable_dirs == []

    def test_scan_matches_rglob_over_pattern_matrix(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Membership, pinned pre-order and 3.11 exact order all match the oracle."""
        from sif.config.settings import Settings

        for key in [k for k in os.environ if k.startswith("SIF_")]:
            monkeypatch.delenv(key, raising=False)
        monkeypatch.setattr(
            "sif.config.settings.get_settings",
            lambda: Settings(watch_ignore_patterns=[]),
        )
        root = (tmp_path / "tree").resolve()
        build_tree(root)

        failures = compare(scanner_module, root)

        assert failures == [], "\n".join(failures)

    def test_edge_patterns_are_pinned(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Absolute raises; trailing-separator, empty and ``..`` patterns match nothing."""
        root = (tmp_path / "tree").resolve()
        root.mkdir()
        (root / "visible.md").write_text("visible", encoding="utf-8")
        _patch_scandir_errors(monkeypatch, {root: PermissionError(errno.EACCES, "denied")})
        scanner = FileScanner()

        with pytest.raises(NotImplementedError, match="Non-relative patterns are unsupported"):
            scanner.scan(root, pattern="/abs/*.md")

        for pattern in ("**/*.md/", "*.md/", "sub1/", "", ".", "../*.md", "sub1/../a.md"):
            result = scanner.scan(root, pattern=pattern)
            assert result.files == [], pattern
            assert result.unreadable_dirs == [root], pattern
