"""CLI regression tests for the ``lex:`` route (issue #10).

``lex:`` resolves to ``SearchType.BM25``, a pure BM25 single-leg route, so
``sif search query "lex:..."`` must construct zero embedding models. It used to
fall into the vector arm of ``query_cmd`` and fail outright on a base install
that has no ``embed`` extra. Every ``lex:`` case below booby-traps the model
constructors (``forbid_model_load=True``, plus ``forbid_reranker=True`` where a
reranker could plausibly be built) so a regression fails loudly instead of
silently loading a model.

The mocked pipeline is the contract boundary here: ``SearchPipeline.search``'s own
BM25 early exit is covered by ``tests/unit/search/test_hybrid.py``.
"""

from __future__ import annotations

from pathlib import Path

from sif.search.anchor import AnchorResolver
from tests.unit.cli.test_anchor_flag import _invoke, _settings


class TestLexRouteConstructsNothing:
    """Issue #10: the BM25 route must never touch an embedding backend."""

    def test_lex_route_runs_without_loading_a_model(self, tmp_path: Path) -> None:
        """``lex:q`` exits 0 and hands the pipeline the verbatim query."""
        result, pipeline, _pipeline_cls, _reranker, from_settings = _invoke(
            tmp_path, ["lex:q"], forbid_model_load=True
        )

        assert result.exit_code == 0, result.output
        from_settings.assert_not_called()
        assert pipeline.search.call_args.args[0] == "lex:q"

    def test_lex_route_passes_no_embedder_no_resolver_no_reranker(self, tmp_path: Path) -> None:
        """Zero construction end to end, not merely a late model load."""
        result, _pipeline, pipeline_cls, _reranker, _from_settings = _invoke(
            tmp_path, ["lex:q"], forbid_model_load=True, forbid_reranker=True
        )

        assert result.exit_code == 0, result.output
        kwargs = pipeline_cls.call_args.kwargs
        assert kwargs["embedder"] is None
        assert kwargs["anchor_resolver"] is None
        assert kwargs["reranker"] is None

    def test_lex_route_keeps_accepting_the_rerank_flag(self, tmp_path: Path) -> None:
        """``--rerank`` stays accepted and inert: no reranker is constructed."""
        result, _pipeline, _pipeline_cls, create_reranker, from_settings = _invoke(
            tmp_path, ["lex:q", "--rerank"], forbid_model_load=True, forbid_reranker=True
        )

        assert result.exit_code == 0, result.output
        from_settings.assert_not_called()
        create_reranker.assert_not_called()

    def test_lex_route_keeps_accepting_the_rerank_setting(self, tmp_path: Path) -> None:
        """``SIF_RERANK_ENABLED=true`` is also accepted, with no reranker built."""
        result, _pipeline, _pipeline_cls, create_reranker, from_settings = _invoke(
            tmp_path,
            ["lex:q"],
            settings=_settings(rerank_enabled=True),
            forbid_model_load=True,
            forbid_reranker=True,
        )

        assert result.exit_code == 0, result.output
        from_settings.assert_not_called()
        create_reranker.assert_not_called()


class TestVectorRoutesStillConstruct:
    """The predicate must not be over-broad: vector routes keep loading."""

    def test_default_hybrid_route_still_loads_the_embedder(self, tmp_path: Path) -> None:
        """A plain query (no prefix) constructs and loads exactly one model."""
        result, _pipeline, _pipeline_cls, _reranker, from_settings = _invoke(tmp_path, ["q"])

        assert result.exit_code == 0, result.output
        from_settings.assert_called_once()

    def test_anchor_route_still_gets_its_resolver(self, tmp_path: Path) -> None:
        """ANCHOR survived the refactor: real resolver, still no model load."""
        result, _pipeline, pipeline_cls, _reranker, from_settings = _invoke(
            tmp_path, ["q", "--anchor"], forbid_model_load=True
        )

        assert result.exit_code == 0, result.output
        from_settings.assert_not_called()
        assert isinstance(pipeline_cls.call_args.kwargs["anchor_resolver"], AnchorResolver)
