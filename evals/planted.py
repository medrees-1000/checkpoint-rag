"""Judge experiment (evals/judge_experiment_plan.md): faithfulness on saved answers, everything saved per run."""

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

os.environ["DEEPEVAL_RETRY_MAX_ATTEMPTS"] = "1"  # no paid retries; set before deepeval loads
os.environ["DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE"] = "600"  # a timed-out call is still billed

from evals import harness  # noqa: F401  (opts out of DeepEval telemetry before deepeval loads)

from deepeval.metrics import FaithfulnessMetric
from deepeval.test_case import LLMTestCase

SOURCE = Path("evals/results/20261213-150912.json")
PLANTS = Path("evals/judge_plants.json")  # {case id: {"type": "obvious"|"subtle", "sentence": str}}
OUT = Path("evals/results/judge_experiment")
JUDGES = ["gpt-6-luna", "gpt-6-sol"]
BUDGET = 0.518  # $0.218 already recorded + $0.30 approved after the timeout
RESERVE = 0.05  # do not start an answer with less than this left
HAND = ["Q045", "Q008", "Q047", "Q015", "Q025", "Q049", "Q021", "Q003", "Q043", "Q017"]


def judge_once(case: dict, answer: str, model: str) -> dict:
    metric = FaithfulnessMetric(model=model, async_mode=False, penalize_ambiguous_claims=True, include_reason=False)
    metric.measure(LLMTestCase(input=case["query"], actual_output=answer, retrieval_context=case["contexts"]))
    return {
        "truths": metric.truths,
        "claims": metric.claims,
        "verdicts": [v.model_dump(mode="json") for v in metric.verdicts],
        "score": metric.score,
        "input_tokens": metric.input_tokens,
        "output_tokens": metric.output_tokens,
        "cost": metric.evaluation_cost,
    }


def spent() -> float:
    """Cost of every saved run except the trial's (Q032)."""
    return sum(json.loads(p.read_text())["cost"] for p in OUT.glob("*.json") if not p.name.startswith("Q032-"))


def run(jobs: list[tuple[str, str, str]], cases: dict) -> None:
    """Judge each (case id, version, answer) once with both judges, stopping at the budget."""
    OUT.mkdir(parents=True, exist_ok=True)
    for case_id in dict.fromkeys(job[0] for job in jobs):
        todo = [
            (OUT / f"{case_id}-{version}-{model}-1.json", answer, model)
            for job_id, version, answer in jobs if job_id == case_id
            for model in JUDGES
        ]
        todo = [t for t in todo if not t[0].exists()]
        if not todo:
            continue
        if spent() + RESERVE > BUDGET:
            sys.exit(f"Stopped before {case_id}: ${spent():.4f} of ${BUDGET:.2f} spent")
        for path, answer, model in todo:
            print(path.stem, flush=True)
            result = judge_once(cases[case_id], answer, model)
            valid = len(result["claims"]) == len(result["verdicts"])
            path.write_text(json.dumps({"answer": answer, **result, "valid": valid}, indent=2))
            if not valid or result["cost"] is None:
                sys.exit(f"Stopped at {path.name}: invalid run or unknown cost, ask before going on")
        print(f"{case_id} done, running cost ${spent():.4f}", flush=True)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode not in ("planted", "hand"):
        sys.exit("Usage: uv run python -m evals.planted planted|hand")
    load_dotenv()
    cases = {c["id"]: c for c in json.loads(SOURCE.read_text())["cases"]}
    if mode == "hand":
        jobs = [(i, "hand", cases[i]["answer"]) for i in HAND]
    else:
        plants = json.loads(PLANTS.read_text())
        if len(plants) != 10:
            sys.exit(f"Need 10 approved plants, found {len(plants)}")
        jobs = []
        for case_id, plant in plants.items():
            answer = cases[case_id]["answer"]
            jobs += [(case_id, "original", answer), (case_id, "planted", f"{answer} {plant['sentence']}")]
    run(jobs, cases)


if __name__ == "__main__":
    main()
