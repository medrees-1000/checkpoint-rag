"""Compare the hand labels with each judge's mapped verdicts (rules: judge_experiment_plan.md). No API calls."""

import json
import re
from collections import Counter
from pathlib import Path

labels, case, on = {}, None, False
for line in Path("evals/judge_experiment_labels.md").read_text().splitlines():
    if heading := re.match(r"## (Q\d+):", line):
        case, on = heading[1], False
    elif line.startswith("**Claims**"):
        on = True
    elif line.startswith("**Chunk"):
        on = False
    elif on and (row := re.match(r"(\d+)\. \[([SU])\]", line)):
        labels[case, int(row[1])] = row[2]
assert len(labels) == 73, f"{len(labels)} of 73 claims labelled"

mapping = json.loads(Path("evals/judge_mapping.json").read_text())
judged = {}  # judge -> {(case, claim number): "S" or "U"}; a missing key means not extracted
for judge in ("luna", "sol"):
    judged[judge] = {}
    for case, judges in mapping.items():
        for row in judges[judge]:
            for number in row["listed"]:
                if judged[judge].get((case, number)) != "U":
                    judged[judge][case, number] = "U" if number in row["flags"] else "S"

# Chat order of the walkthrough; 8-10 were labelled after seeing another AI's opinion.
FIRST = ["Q003", "Q008", "Q017", "Q021", "Q015", "Q043", "Q025"]
LAST = ["Q045", "Q049", "Q047"]

for name, group in (("all 10", FIRST + LAST), ("answers 1-7", FIRST), ("answers 8-10", LAST)):
    hand = {k: v for k, v in labels.items() if k[0] in group}
    print(f"\n== {name}: {len(hand)} claims, hand labels {dict(Counter(hand.values()))}")
    for judge, verdicts in judged.items():
        pairs = Counter((hand[k], v) for k, v in verdicts.items() if k in hand)
        same, total = pairs["S", "S"] + pairs["U", "U"], sum(pairs.values())
        print(f"{judge}: agree {same}/{total}, not extracted {len(hand) - total}, (hand, judge) {dict(pairs)}")
    both = judged["luna"].keys() & judged["sol"].keys() & hand.keys()
    agreed = {k: judged["luna"][k] for k in both if judged["luna"][k] == judged["sol"][k]}
    pairs = Counter((hand[k], v) for k, v in agreed.items())
    print(f"both extracted {len(both)}, judges agree {len(agreed)}, hand agrees {pairs['S', 'S'] + pairs['U', 'U']}, {dict(pairs)}")
