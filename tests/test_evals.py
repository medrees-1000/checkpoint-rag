import json
from types import SimpleNamespace

from evals import harness


def test_run_writes_scores_summary_and_pass_flags(tmp_path, monkeypatch):
    test_set = tmp_path / "set.json"
    test_set.write_text(json.dumps({"queries": [{"id": "q1", "query": "q", "ground_truth_answer": "g"}]}))
    monkeypatch.setattr(harness.retrieve, "load_chunks", lambda: [])
    monkeypatch.setattr(harness, "ask", lambda q, c: {"answer": "a", "sources": [], "contexts": ["t"]})
    scores = {"faithfulness": {"score": 0.5, "reason": ""}, "context_precision": {"score": 1.0, "reason": ""}}
    monkeypatch.setattr(harness, "score_case", lambda *args: scores)

    report = json.loads(harness.run(test_set, tmp_path / "out").read_text())

    assert report["passed"] == {"faithfulness": False, "context_precision": True}


def test_score_case_returns_all_metrics_and_is_strict_on_faithfulness(monkeypatch):
    made = {}

    def fake(name):
        def build(**kwargs):
            made[name] = kwargs
            return SimpleNamespace(measure=lambda case: None, score=1.0, reason="ok")

        return build

    monkeypatch.setattr(harness, "FaithfulnessMetric", fake("faithfulness"))
    monkeypatch.setattr(harness, "ContextualPrecisionMetric", fake("context_precision"))
    monkeypatch.setattr(harness, "AnswerRelevancyMetric", fake("answer_relevancy"))

    scores = harness.score_case("q", "g", {"answer": "a", "sources": [], "contexts": ["t"]})

    assert set(scores) == {*harness.TARGETS, "answer_relevancy"}
    assert scores["faithfulness"] == {"score": 1.0, "reason": "ok"}
    assert made["faithfulness"]["penalize_ambiguous_claims"] is True
