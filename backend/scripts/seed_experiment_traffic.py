"""Seed experiment traffic so Flagsmith can compute per-variant inference.

Evaluates N shipment identities through the local FastAPI backend (which records
an exposure and a decision-time event per identity), then sends
recommendation_accepted conversions at a different rate per arm so the arms are
distinguishable.

Usage:
    python backend/scripts/seed_experiment_traffic.py --count 240
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from collections import Counter

BASE = "http://127.0.0.1:8000"

# Acceptance rate per arm, so the arms differ rather than all being 100%.
ACCEPT_RATE = {
    "multi_agent": 0.85,
    "predictive_ai": 0.70,
    "rule_based": 0.45,
    "control": 0.30,
}


def post(path: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{BASE}{path}", data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.load(response)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=240)
    parser.add_argument("--prefix", default="SEED")
    args = parser.parse_args()

    arms: Counter[str] = Counter()
    accepted: Counter[str] = Counter()
    failures = 0

    for index in range(args.count):
        shipment_id = f"{args.prefix}-{index:04d}"
        try:
            result = post("/api/flags/strategy", {"shipment_id": shipment_id})
        except urllib.error.URLError as exc:
            failures += 1
            print(f"{shipment_id} strategy failed: {exc}")
            continue

        arm = result.get("variant") or "unknown"
        arms[arm] += 1

        rate = ACCEPT_RATE.get(arm, 0.5)
        # Deterministic spread instead of random, so reruns are reproducible.
        if (index % 100) / 100.0 < rate:
            try:
                post(
                    "/api/flags/conversion",
                    {"shipment_id": shipment_id, "strategy": arm},
                )
                accepted[arm] += 1
            except urllib.error.URLError as exc:
                failures += 1
                print(f"{shipment_id} conversion failed: {exc}")

        if (index + 1) % 40 == 0:
            print(f"progress {index + 1}/{args.count} arms={dict(arms)}", flush=True)

    print("exposures:", dict(arms))
    print("acceptances:", dict(accepted))
    print("failures:", failures)


if __name__ == "__main__":
    main()
