#!/usr/bin/env bash
# Attaches the two directional metrics to experiment 1520 so Flagsmith can
# compute "Chance to be best" and "Lift vs control".
#
# Metric 1584 (Disruption Detection Count) is direction=informational, so it can
# never produce a winning variation. 1582 (up) and 1583 (down) can.
#
# Requires the Flagsmith CLI to be logged in: flagsmith login
# Usage: bash backend/scripts/attach_experiment_metrics.sh
set -euo pipefail

ENV_KEY=DrVj8YDbKH6WKebf7PBpty
EXPERIMENT=1520

attach() {
  local metric=$1 aggregation=$2 direction=$3
  echo "==> attaching metric ${metric} (${aggregation}, ${direction})"
  flagsmith api "api/v1/environments/${ENV_KEY}/experiments/${EXPERIMENT}/metrics/" \
    -X POST \
    -F metric="${metric}" \
    -F aggregation="${aggregation}" \
    -F direction="${direction}" \
    -F expected_direction=increase
  echo
}

attach 1582 occurrence up
attach 1583 mean down

echo "==> verifying"
flagsmith api "api/v1/environments/${ENV_KEY}/experiments/${EXPERIMENT}/" \
  | python -c "import sys,json;[print(json.dumps(m)) for m in json.load(sys.stdin)['metrics']]"
