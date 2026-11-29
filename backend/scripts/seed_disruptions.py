"""Seed disruption_detected events so the primary experiment metric has data.

The experiment's primary metric is "Disruption Detection Count" (1584, count,
event disruption_detected). It reads 0 for every arm because the app only ever
sent one disruption event, and a count metric with no variance cannot produce a
delta or credible interval.

This evaluates identities through the local backend (recording an exposure per
identity), then sends disruption_detected at a different rate per arm so the
arms are distinguishable.

Usage:
    python backend/scripts/seed_disruptions.py --count 240
"""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from collections import Counter

BASE = "http://127.0.0.1:8000"

# Fraction of each arm's identities that report a disruption.
DISRUPTION_RATE = {
    "multi_agent": 0.60,
    "predictive_ai": 0.40,
    "rule_based": 0.25,
    "control": 0.10,
}

REASONS = ["late_delivery", "stockout", "route_deviation", "supplier_delay"]


def post(path: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    request = urllib.request.Request(
        f"{BASE}{path}", data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=240)
    parser.add_argument("--prefix", default="DISRUPT")
    args = parser.parse_args()

    arms: Counter[str] = Counter()
    disruptions: Counter[str] = Counter()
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

        rate = DISRUPTION_RATE.get(arm, 0.3)
        # Deterministic spread so reruns are reproducible.
        if (index % 100) / 100.0 < rate:
            try:
                post(
                    "/api/flags/disruption",
                    {
                        "shipment_id": shipment_id,
                        "strategy": arm,
                        "reason": REASONS[index % len(REASONS)],
                    },
                )
                disruptions[arm] += 1
            except urllib.error.URLError as exc:
                failures += 1
                print(f"{shipment_id} disruption failed: {exc}")

        if (index + 1) % 40 == 0:
            print(f"progress {index + 1}/{args.count} arms={dict(arms)}", flush=True)

    print("exposures:", dict(arms))
    print("disruptions:", dict(disruptions))
    print("failures:", failures)


if __name__ == "__main__":
    main()
