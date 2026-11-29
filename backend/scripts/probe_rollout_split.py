"""Check which arm the SDK serves for a sample of identities.

Reads the live flag through the same client the backend uses, without sending
exposure events, and prints how many identities land in each arm. Use it after
changing an experiment's variation split: control only appears once the
variations total less than 100%.

Usage:
    python backend/scripts/probe_rollout_split.py --count 400
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from pathlib import Path

os.environ.setdefault("FLAGSMITH_ENABLE_EVENTS", "false")

# Allow `python backend/scripts/probe_rollout_split.py` from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.integrations.flagsmith.client import get_flagsmith_client  # noqa: E402

FEATURE = "ai_decision_strategy"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=400)
    parser.add_argument("--prefix", default="PROBE")
    args = parser.parse_args()

    client = get_flagsmith_client()
    arms: Counter[str] = Counter()
    values: Counter[str] = Counter()
    enrolled: Counter[str] = Counter()

    for index in range(args.count):
        identity = f"{args.prefix}-{index:04d}"
        flag = client.get_identity_flags(identity).get_flag(FEATURE)
        variant = getattr(flag, "variant", None)
        experiment = getattr(flag, "experiment", None)
        in_experiment = bool(getattr(experiment, "in_experiment", False))
        arms[variant or "(no variant)"] += 1
        values[str(flag.value)] += 1
        # Only in_experiment identities get an exposure event, so this is the
        # number that decides whether an arm shows up in the results at all.
        enrolled[f"{variant or '(no variant)'} / in_experiment={in_experiment}"] += 1

    print(f"identities: {args.count}")
    for arm, count in arms.most_common():
        print(f"  {arm:<16} {count:>4}  {count / args.count:6.1%}")
    print("values:", dict(values))
    print("exposure eligibility:")
    for key, count in enrolled.most_common():
        print(f"  {key:<40} {count:>4}")


if __name__ == "__main__":
    main()
