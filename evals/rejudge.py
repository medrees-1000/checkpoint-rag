"""Re-score a saved results file with another judge, without generating new answers."""

import json
import sys
from pathlib import Path
from statistics import mean

from dotenv import load_dotenv

from evals import harness


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("Usage: uv run python -m evals.rejudge <results.json> <judge-model>")
    source, harness.JUDGE_MODEL = Path(sys.argv[1]), sys.argv[2]
    load_dotenv()
    report = json.loads(source.read_text())
    queries = json.loads(Path("evals/test_set.json").read_text())["queries"]
    expected = {q["id"]: q["ground_truth_answer"] for q in queries}
    out = source.with_name(f"{source.stem}-judge-{harness.JUDGE_MODEL}.json")

    for case in report["cases"]:
        print(case["id"], flush=True)
        case["first_scores"] = case["scores"]
        case["scores"] = harness.score_case(case["query"], expected[case["id"]], case)

    report["first_summary"] = report["summary"]
    report["summary"] = {n: mean(c["scores"][n]["score"] for c in report["cases"]) for n in report["cases"][0]["scores"]}
    report["passed"] = {n: report["summary"][n] >= t for n, t in harness.TARGETS.items()}
    report["settings"]["judge_model"] = harness.JUDGE_MODEL
    out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report["summary"], indent=2), f"Wrote {out}", sep="\n")


if __name__ == "__main__":
    main()
