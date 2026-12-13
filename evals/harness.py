"""Run evals/test_set.json through the pipeline, score it and write JSON to evals/results/."""

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from statistics import mean

from dotenv import load_dotenv

# Must be set before deepeval is imported: it sends usage data otherwise.
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")

from deepeval.metrics import AnswerRelevancyMetric, ContextualPrecisionMetric, FaithfulnessMetric  # noqa: E402
from deepeval.test_case import LLMTestCase  # noqa: E402

from src import generate, retrieve  # noqa: E402
from src.pipeline import ask  # noqa: E402

JUDGE_MODEL = "gpt-6-luna"  # shortcut: same model as the generator, compare a stronger judge if time allows
TARGETS = {"faithfulness": 0.70, "context_precision": 0.60}


def score_case(question: str, expected_answer: str, result: dict) -> dict:
    """Score one answered question with all three metrics.

    Args:
        question: The test question.
        expected_answer: The golden answer from the test set.
        result: What ask() returned: "answer", "sources" and "contexts".

    Returns:
        {"faithfulness": {"score": float, "reason": str},
         "context_precision": {...}, "answer_relevancy": {...}}
    """
    test_case = LLMTestCase(
        input=question, 
        actual_output=result["answer"], 
        expected_output=expected_answer,
        retrieval_context=result["contexts"]
        )

    faithfulness = FaithfulnessMetric(
        model=JUDGE_MODEL,
        async_mode=False,
        penalize_ambiguous_claims=True,
    )
    precision = ContextualPrecisionMetric(
        model=JUDGE_MODEL,
        async_mode=False,
    )
    
    relevancy = AnswerRelevancyMetric(model=JUDGE_MODEL, async_mode=False)
    relevancy.measure(test_case)
    faithfulness.measure(test_case)
    precision.measure(test_case)
    
    return {
        "faithfulness": {
            "score": faithfulness.score,
            "reason": faithfulness.reason,
        },
        "answer_relevancy": {"score": relevancy.score, "reason": relevancy.reason},
        "context_precision": {
            "score": precision.score,
            "reason": precision.reason,
        },
    }


def run(test_set: Path, results_dir: Path, limit: int | None = None) -> Path:
    """Answer and score each query, then write one JSON file and return its path."""
    queries = json.loads(test_set.read_text())["queries"][:limit]
    chunks = retrieve.load_chunks()

    cases = []
    for number, query in enumerate(queries, start=1):
        print(f"{number}/{len(queries)} {query['id']}", flush=True)
        result = ask(query["query"], chunks)
        scores = score_case(query["query"], query["ground_truth_answer"], result)
        cases.append({"id": query["id"], "query": query["query"], **result, "scores": scores})

    summary = {name: mean(c["scores"][name]["score"] for c in cases) for name in cases[0]["scores"]}
    report = {
        "settings": {
            "retrieval_mode": retrieve.RETRIEVAL_MODE,
            "k": retrieve.TOP_K,
            "generation_model": generate.GENERATION_MODEL,
            "judge_model": JUDGE_MODEL,
            "queries": len(cases),
        },
        "summary": summary,
        "passed": {name: summary[name] >= target for name, target in TARGETS.items()},
        "cases": cases,
    }
    results_dir.mkdir(parents=True, exist_ok=True)
    path = results_dir / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(report, indent=2))
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Score the RAG pipeline.")
    parser.add_argument("--limit", type=int, help="only the first N queries, for a cheap trial")
    args = parser.parse_args()
    load_dotenv()
    path = run(Path("evals/test_set.json"), Path("evals/results"), args.limit)
    print(json.dumps(json.loads(path.read_text())["summary"], indent=2), f"Wrote {path}", sep="\n")


if __name__ == "__main__":
    main()
