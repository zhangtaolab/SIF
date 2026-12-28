"""Tests for VectorSearcher bulk_delete_scope and its bulk callers.

Proves two things together:
1. During a bulk scope, per-document vector purges never issue the unindexed
   ``DELETE FROM document_embeddings WHERE document_id = ?`` full-table scan.
2. Correctness is unchanged: exact vectors are removed (including non-standard
   ``embedding_id`` values and vectors written before the scope), shadow rows
   stay consistent (D-09), and untouched documents keep their vectors.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from pathlib import Path
from typing import cast
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from sif.cli.main import cli
from sif.config.settings import Settings, get_settings
from sif.core.models import Collection, Document, DocumentChunk
from sif.database.database import Database
from sif.database.repositories import (
    CollectionRepository,
    DocumentChunkRepository,
    DocumentRepository,
)
from sif.indexing.incremental import IncrementalIndexer
from sif.search.vector import VectorSearcher


DIM = 8


class _RecordingConnection:
    """Connection proxy recording ``execute`` SQL statements without changing behavior."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self.statements: list[str] = []

    def execute(self, sql: str, parameters: tuple[object, ...] = ()) -> sqlite3.Cursor:
        self.statements.append(sql)
        return self._conn.execute(sql, parameters)

    def executemany(self, sql: str, seq: list[tuple[object, ...]]) -> sqlite3.Cursor:
        self.statements.append(sql)
        return self._conn.executemany(sql, seq)

    def __getattr__(self, name: str):
        return getattr(self._conn, name)


@pytest.fixture(autouse=True)
def _clean_settings_cache() -> Generator[None, None, None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _open_index_db(db_path: Path, *, dim: int = DIM) -> Database:
    db = Database(db_path)
    db.init_schema(embedding_dim=dim)
    return db


def _vector_count(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT COUNT(*) FROM document_embeddings").fetchone()[0])


def _vectors_for_doc(conn: sqlite3.Connection, doc_id: str) -> list[str]:
    return [
        row[0]
        for row in conn.execute(
            "SELECT embedding_id FROM document_embeddings "
            "WHERE document_id = ? ORDER BY embedding_id",
            (doc_id,),
        ).fetchall()
    ]


def _shadow_doc_ids(conn: sqlite3.Connection) -> set[str]:
    return {row[0] for row in conn.execute("SELECT document_id FROM embedded_documents").fetchall()}


def _seed_doc(conn: sqlite3.Connection, coll_id: str, path: Path, body: str) -> str:
    doc = DocumentRepository(conn).create(
        Document(path=str(path), collection_id=coll_id, content=body, title=path.stem)
    )
    DocumentChunkRepository(conn).create(
        DocumentChunk(
            content=body,
            sequence=0,
            start_pos=0,
            end_pos=len(body),
            document_id=doc.id,
        )
    )
    return doc.id


def test_scope_cleans_up_on_exception(tmp_path: Path) -> None:
    db = _open_index_db(tmp_path / "sif.db")
    try:
        searcher = VectorSearcher(db.connection, embedding_dim=DIM)
        assert searcher._bulk_ids_by_doc is None
        with searcher.bulk_delete_scope():
            assert searcher._bulk_ids_by_doc is not None
            with pytest.raises(RuntimeError, match="boom"):
                raise RuntimeError("boom")
        assert searcher._bulk_ids_by_doc is None
    finally:
        db.close()


def test_scope_preloads_prior_vectors_and_deletes_nonstandard_ids(tmp_path: Path) -> None:
    db = _open_index_db(tmp_path / "sif.db")
    try:
        conn = db.connection
        with conn:
            coll = CollectionRepository(conn).create(Collection(name="c", path=str(tmp_path)))
            doc_a = _seed_doc(conn, coll.id, tmp_path / "a.md", "body a")
            doc_b = _seed_doc(conn, coll.id, tmp_path / "b.md", "body b")

        # Written by a *different* VectorSearcher instance before scope starts.
        other = VectorSearcher(conn, embedding_dim=DIM)
        with conn:
            other.add_embedding("custom-a1", doc_a, "chunk-a1", [0.1] * DIM)
            other.add_embedding("custom-a2", doc_a, "chunk-a2", [0.2] * DIM)
            other.add_embedding("custom-b1", doc_b, "chunk-b1", [0.3] * DIM)

        searcher = VectorSearcher(conn, embedding_dim=DIM)
        with conn, searcher.bulk_delete_scope():
            removed_a = searcher.delete_embeddings_by_document(doc_a)

        assert removed_a == 2
        assert _vectors_for_doc(conn, doc_a) == []
        assert _vectors_for_doc(conn, doc_b) == ["custom-b1"]
        assert _shadow_doc_ids(conn) == {doc_b}
        assert searcher._bulk_ids_by_doc is None

        # Outside scope falls back to the original SQL path.
        with conn:
            removed_b = searcher.delete_embeddings_by_document(doc_b)
        assert removed_b == 1
        assert _vector_count(conn) == 0
    finally:
        db.close()


def test_scope_tracks_inserts_made_during_scope(tmp_path: Path) -> None:
    db = _open_index_db(tmp_path / "sif.db")
    try:
        conn = db.connection
        with conn:
            coll = CollectionRepository(conn).create(Collection(name="c", path=str(tmp_path)))
            doc_a = _seed_doc(conn, coll.id, tmp_path / "a.md", "body a")
            doc_b = _seed_doc(conn, coll.id, tmp_path / "b.md", "body b")

        searcher = VectorSearcher(conn, embedding_dim=DIM)
        with conn, searcher.bulk_delete_scope():
            searcher.add_embedding("e1", doc_a, "c1", [0.1] * DIM)
            searcher.add_embeddings_batch(
                [
                    ("e2", doc_a, "c2", [0.2] * DIM),
                    ("e3", doc_b, "c3", [0.3] * DIM),
                ]
            )
            # Re-purge a document whose new vectors were inserted inside scope.
            assert searcher.delete_embeddings_by_document(doc_a) == 2
            assert _vectors_for_doc(conn, doc_a) == []
            assert searcher.delete_embeddings_by_document(doc_b) == 1

        assert _vector_count(conn) == 0
        assert _shadow_doc_ids(conn) == set()
    finally:
        db.close()


def test_vec0_duplicate_embedding_id_rejected_without_stale_cache(tmp_path: Path) -> None:
    """vec0 rejects duplicate embedding_id PKs even with INSERT OR REPLACE.

    Because the failed statement never inserts, the cache stays exact: deleting
    doc_b afterwards must not touch doc_a's vector.
    """
    db = _open_index_db(tmp_path / "sif.db")
    try:
        conn = db.connection
        with conn:
            coll = CollectionRepository(conn).create(Collection(name="c", path=str(tmp_path)))
            doc_a = _seed_doc(conn, coll.id, tmp_path / "a.md", "body a")
            doc_b = _seed_doc(conn, coll.id, tmp_path / "b.md", "body b")

        searcher = VectorSearcher(conn, embedding_dim=DIM)
        with searcher.bulk_delete_scope():
            with conn:
                searcher.add_embedding("shared-eid", doc_a, "ca", [0.1] * DIM)
            with pytest.raises(sqlite3.OperationalError, match="UNIQUE constraint failed"), conn:
                searcher.add_embedding("shared-eid", doc_b, "cb", [0.2] * DIM)
            with conn:
                assert searcher.delete_embeddings_by_document(doc_b) == 0
                assert searcher.delete_embeddings_by_document(doc_a) == 1

        assert _vector_count(conn) == 0
    finally:
        db.close()


def test_scope_never_executes_unindexed_delete_or_multiple_preloads(tmp_path: Path) -> None:
    db = _open_index_db(tmp_path / "sif.db")
    try:
        raw_conn = db.connection
        doc_ids = []
        with raw_conn:
            coll = CollectionRepository(raw_conn).create(Collection(name="c", path=str(tmp_path)))
            for i in range(40):
                did = _seed_doc(raw_conn, coll.id, tmp_path / f"d{i}.md", f"body {i}")
                doc_ids.append(did)
        # Insert via another real connection with schema loaded (Database path)
        other_db = Database(tmp_path / "sif.db")
        try:
            with other_db.connection:
                other_searcher = VectorSearcher(other_db.connection, embedding_dim=DIM)
                items: list[tuple[str, str, str | None, list[float]]] = [
                    (f"e-{i}-{k}", did, f"c-{i}-{k}", [0.01 * (i + 1)] * DIM)
                    for i, did in enumerate(doc_ids)
                    for k in range(3)
                ]
                other_searcher.add_embeddings_batch(items)
        finally:
            other_db.close()

        rec = _RecordingConnection(raw_conn)
        searcher = VectorSearcher(cast(sqlite3.Connection, rec), embedding_dim=DIM)
        with searcher.bulk_delete_scope():
            removed = sum(searcher.delete_embeddings_by_document(did) for did in doc_ids)

        assert removed == 120
        full_scans = [
            s for s in rec.statements if "DELETE FROM document_embeddings WHERE document_id" in s
        ]
        preloads = [
            s
            for s in rec.statements
            if "SELECT document_id, embedding_id FROM document_embeddings" in s
        ]
        assert full_scans == []
        assert len(preloads) == 1
        assert _vector_count(raw_conn) == 0
    finally:
        db.close()


def test_incremental_update_collection_purges_vectors_inside_bulk_scope(tmp_path: Path) -> None:
    root = tmp_path / "notes"
    root.mkdir()
    (root / "a.md").write_text("# A\n\nalpha v1\n", encoding="utf-8")
    (root / "b.md").write_text("# B\n\nbeta v1\n", encoding="utf-8")
    (root / "c.md").write_text("# C\n\ngamma v1\n", encoding="utf-8")

    db = _open_index_db(tmp_path / "sif.db")
    try:
        conn = db.connection
        with conn:
            coll = CollectionRepository(conn).create(Collection(name="notes", path=str(root)))
        indexer = IncrementalIndexer(conn)
        first = indexer.update_collection(coll)
        assert first.added == 3

        docs_by_name = {
            Path(p).name: doc_id
            for doc_id, p in conn.execute(
                "SELECT id, path FROM documents WHERE collection_id = ?", (coll.id,)
            ).fetchall()
        }
        # Store vectors through a separate VectorSearcher instance.
        other = VectorSearcher(conn, embedding_dim=DIM)
        with conn:
            for name, did in docs_by_name.items():
                other.add_embedding(f"e-{name}", did, f"chunk-{name}", [0.1] * DIM)

        (root / "a.md").write_text("# A\n\nalpha v2 changed body\n", encoding="utf-8")
        (root / "b.md").unlink()

        bulk_flags: list[bool] = []
        orig = VectorSearcher.delete_embeddings_by_document

        def spy(self: VectorSearcher, doc_id: str) -> int:
            bulk_flags.append(self._bulk_ids_by_doc is not None)
            return orig(self, doc_id)

        with patch.object(VectorSearcher, "delete_embeddings_by_document", spy):
            res = indexer.update_collection(coll)

        assert res.removed == 1
        assert res.updated >= 1
        assert len(bulk_flags) == 2
        assert bulk_flags == [True, True]
        assert _vectors_for_doc(conn, docs_by_name["a.md"]) == []
        assert _vectors_for_doc(conn, docs_by_name["b.md"]) == []
        assert _vectors_for_doc(conn, docs_by_name["c.md"]) == ["e-c.md"]
        assert _shadow_doc_ids(conn) == {docs_by_name["c.md"]}
    finally:
        db.close()


def test_incremental_update_collection_without_purger_still_works(tmp_path: Path) -> None:
    root = tmp_path / "notes"
    root.mkdir()
    (root / "a.md").write_text("# A\n\nalpha\n", encoding="utf-8")

    db = _open_index_db(tmp_path / "sif.db")
    try:
        conn = db.connection
        with conn:
            coll = CollectionRepository(conn).create(Collection(name="notes", path=str(root)))
        indexer = IncrementalIndexer(conn)
        indexer._vector_purger = None
        res = indexer.update_collection(coll)
        assert res.added == 1
    finally:
        db.close()


def test_incremental_update_paths_uses_bulk_scope(tmp_path: Path) -> None:
    root = tmp_path / "notes"
    root.mkdir()
    a_path = root / "a.md"
    b_path = root / "b.md"
    a_path.write_text("# A\n\nalpha v1\n", encoding="utf-8")
    b_path.write_text("# B\n\nbeta v1\n", encoding="utf-8")

    db = _open_index_db(tmp_path / "sif.db")
    try:
        conn = db.connection
        with conn:
            coll = CollectionRepository(conn).create(Collection(name="notes", path=str(root)))
        indexer = IncrementalIndexer(conn)
        indexer.update_collection(coll)

        docs_by_name = {
            Path(p).name: doc_id
            for doc_id, p in conn.execute(
                "SELECT id, path FROM documents WHERE collection_id = ?", (coll.id,)
            ).fetchall()
        }
        with conn:
            searcher = VectorSearcher(conn, embedding_dim=DIM)
            for name, did in docs_by_name.items():
                searcher.add_embedding(f"e-{name}", did, f"c-{name}", [0.2] * DIM)

        a_path.write_text("# A\n\nalpha v2\n", encoding="utf-8")
        b_path.unlink()

        bulk_flags: list[bool] = []
        orig = VectorSearcher.delete_embeddings_by_document

        def spy(self: VectorSearcher, doc_id: str) -> int:
            bulk_flags.append(self._bulk_ids_by_doc is not None)
            return orig(self, doc_id)

        with patch.object(VectorSearcher, "delete_embeddings_by_document", spy):
            indexer.update_paths(coll, [a_path, b_path])

        assert bulk_flags
        assert all(bulk_flags)
        assert _vectors_for_doc(conn, docs_by_name["a.md"]) == []
        assert _vectors_for_doc(conn, docs_by_name["b.md"]) == []
    finally:
        db.close()


def test_collection_remove_cli_uses_bulk_scope(tmp_path: Path) -> None:
    db_path = tmp_path / "sif.db"
    db = _open_index_db(db_path)
    try:
        conn = db.connection
        with conn:
            notes_coll = CollectionRepository(conn).create(
                Collection(name="notes", path=str(tmp_path / "notes"))
            )
            keep_coll = CollectionRepository(conn).create(
                Collection(name="keeper", path=str(tmp_path / "keeper"))
            )
        with conn:
            notes_ids = [
                _seed_doc(
                    conn,
                    notes_coll.id,
                    tmp_path / "notes" / f"n{i}.md",
                    f"body {i}",
                )
                for i in range(3)
            ]
            keep_id = _seed_doc(conn, keep_coll.id, tmp_path / "keeper" / "k.md", "keep")

        other = VectorSearcher(conn, embedding_dim=DIM)
        with conn:
            for did in [*notes_ids, keep_id]:
                other.add_embedding(f"e-{did}", did, f"c-{did}", [0.3] * DIM)
    finally:
        db.close()

    bulk_flags: list[bool] = []
    orig = VectorSearcher.delete_embeddings_by_document

    def spy(self: VectorSearcher, doc_id: str) -> int:
        bulk_flags.append(self._bulk_ids_by_doc is not None)
        return orig(self, doc_id)

    with (
        patch("sif.config.settings.get_settings", return_value=Settings(embedding_dim=DIM)),
        patch.object(VectorSearcher, "delete_embeddings_by_document", spy),
    ):
        result = CliRunner().invoke(
            cli,
            ["--index", str(db_path), "collection", "remove", "notes"],
            input="y\n",
            env={"COLUMNS": "200"},
        )

    assert result.exit_code == 0, result.output
    assert len(bulk_flags) == 3
    assert bulk_flags == [True, True, True]

    verify_db = _open_index_db(db_path)
    try:
        vconn = verify_db.connection
        remaining_docs = {r[0] for r in vconn.execute("SELECT id FROM documents").fetchall()}
        assert remaining_docs == {keep_id}
        assert _vector_count(vconn) == 1
        assert _vectors_for_doc(vconn, keep_id) == [f"e-{keep_id}"]
        assert _shadow_doc_ids(vconn) == {keep_id}
    finally:
        verify_db.close()
