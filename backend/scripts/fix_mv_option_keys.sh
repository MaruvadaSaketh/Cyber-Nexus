#!/usr/bin/env bash
# Sets unique keys on the ai_decision_strategy multivariate options so Flagsmith
# can attribute experiment exposures to a named arm.
#
# Without keys the SDK sends {"value": "control"} and the warehouse cannot map
# that value to an experiment arm, so every exposure is discarded.
#
# Requires the Flagsmith CLI to be logged in: flagsmith login
# Usage: bash backend/scripts/fix_mv_option_keys.sh
set -euo pipefail

PROJECT=54475
FEATURE=299218

put_option() {
  local id=$1 value=$2 key=$3 weight=$4
  echo "==> mv-option ${id}: ${value} (${weight}%) key=${key}"
  flagsmith api "api/v1/projects/${PROJECT}/features/${FEATURE}/mv-options/${id}/" \
    -X PUT \
    -F feature="${FEATURE}" \
    -F type=unicode \
    -F string_value="${value}" \
    -F default_percentage_allocation="${weight}" \
    -F key="${key}"
  echo
}

put_option 36248 rule_based    control       34
put_option 36249 predictive_ai predictive_ai 33
put_option 36250 multi_agent   multi_agent   33

echo "==> verifying"
for id in 36248 36249 36250; do
  flagsmith api "api/v1/projects/${PROJECT}/features/${FEATURE}/mv-options/${id}/"
  echo
done
