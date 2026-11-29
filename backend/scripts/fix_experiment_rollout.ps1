# Gives the experiment's Control arm traffic so Flagsmith can compute
# "Winning variation", "Chance to be best" and "Lift vs control".
#
# Cause: the experiment's variation split allocates 34 + 33 + 33 = 100% of the
# rollout cohort to variations, leaving 0% for control. Control is not a
# variation: it is the flag's own value, and it takes whatever the variations
# don't allocate. With 0% left over, control gets no exposures, so it has no
# baseline and every metric's inference is null - which is why the summary
# cards and the Control row stay blank.
#
# The allocation that matters lives on the EXPERIMENT's rollout, not on the
# mv-options. Editing mv-option default_percentage_allocation does not change it.
#
# Target split (rollout stays at 100%, so every identity is counted):
#     Control     rule_based     34%   (unallocated remainder)
#     Variant_1   predictive_ai  33%
#     Variant_2   multi_agent    33%
#     Variant_3   rule_based      0%   (duplicate of Control, retired)
#
# The rollout is NOT writable through PUT/PATCH on the experiment itself; that
# returns "Cannot change the rollout via this endpoint; use the rollout
# endpoint instead." The rollout endpoint is a PATCH on
#     api/v1/environments/<env key>/experiments/<id>/rollout/
# and takes exactly the ExperimentRolloutSerializer shape:
#     {enabled, rollout_percentage, feature_state_value,
#      multivariate_feature_state_values[{multivariate_feature_option,
#                                         percentage_allocation}]}
# `audience` is omitted on purpose: the stored audience is kept, and an
# experiment that has started refuses audience changes.
#
# Run from PowerShell (NOT WSL bash - the flagsmith CLI is a Node shim that WSL
# cannot resolve: "exec: node: not found"):
#   powershell -NoProfile -ExecutionPolicy Bypass -File backend/scripts/fix_experiment_rollout.ps1
#
# Add -DryRun to print the plan without changing anything:
#   powershell -NoProfile -ExecutionPolicy Bypass -File backend/scripts/fix_experiment_rollout.ps1 -DryRun
#
# Requires the Flagsmith CLI to be logged in: flagsmith login

param(
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'

# NOTE: PowerShell variables are case-insensitive. Do not name a variable
# $experiment while $Experiment holds the id - it overwrites it.
$EnvKey = 'DrVj8YDbKH6WKebf7PBpty'
$ExpId = 1520

$TargetAllocation = @{
    '36248' = 0.0    # rule_based duplicate -> retired, control takes this traffic
    '36249' = 33.0   # predictive_ai
    '36250' = 33.0   # multi_agent
}

if (-not (Get-Command flagsmith -ErrorAction SilentlyContinue)) {
    throw "flagsmith CLI not found on PATH. Install with: npm i @flagsmith/cli -g"
}

$baseUrl = "api/v1/environments/$EnvKey/experiments/$ExpId/"
$rolloutUrl = "${baseUrl}rollout/"

Write-Host "==> reading experiment $ExpId"
$expObj = flagsmith api $baseUrl | ConvertFrom-Json
if (-not $expObj -or -not $expObj.experiment_rollout) {
    throw "Could not read experiment $ExpId"
}

$rolloutObj = $expObj.experiment_rollout
$before = 0
foreach ($mv in $rolloutObj.multivariate_feature_state_values) {
    $before += $mv.percentage_allocation
    Write-Host ("    option {0} -> {1}%" -f $mv.multivariate_feature_option, $mv.percentage_allocation)
}
Write-Host ("    rollout {0}%, variants total {1}%, Control headroom {2}%" -f `
        $rolloutObj.rollout_percentage, $before, (100 - $before))

Write-Host ""
Write-Host "==> planned split"
$variants = @()
$planned = 0
foreach ($mv in $rolloutObj.multivariate_feature_state_values) {
    $id = [string]$mv.multivariate_feature_option
    $weight = [double]$mv.percentage_allocation
    if ($TargetAllocation.ContainsKey($id)) {
        $weight = [double]$TargetAllocation[$id]
    }
    $planned += $weight
    $variants += @{
        multivariate_feature_option = [int]$id
        percentage_allocation      = $weight
    }
    Write-Host ("    option {0} -> {1}%" -f $id, $weight)
}
Write-Host ("    rollout {0}%, variants total {1}%, Control {2}%" -f `
        $rolloutObj.rollout_percentage, $planned, (100 - $planned))

if ($planned -ge 100) {
    throw "Planned split totals $planned% - Control would still get no traffic. Aborting."
}

$body = @{
    enabled                           = [bool]$rolloutObj.enabled
    rollout_percentage                = [double]$rolloutObj.rollout_percentage
    feature_state_value               = @{
        type  = [string]$rolloutObj.feature_state_value.type
        value = [string]$rolloutObj.feature_state_value.value
    }
    multivariate_feature_state_values = $variants
}

$payload = $body | ConvertTo-Json -Depth 8

if ($DryRun) {
    Write-Host ""
    Write-Host "==> -DryRun set: nothing was changed. Body that would be PATCHed:"
    Write-Host $payload
    exit 0
}

# -F would send a string, not an object, so write the payload to a temp file and
# pass it with --input.
#
# Set-Content -Encoding UTF8 writes a BOM in Windows PowerShell 5.1 (verified:
# EF BB BF), and the Flagsmith API rejects it with "Unexpected UTF-8 BOM".
# Write BOM-less UTF-8 instead.
$tmpFile = Join-Path ([System.IO.Path]::GetTempPath()) "flagsmith_rollout_$ExpId.json"
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($tmpFile, $payload, $utf8NoBom)

$bytes = [System.IO.File]::ReadAllBytes($tmpFile)
if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
    throw "Temp payload still has a UTF-8 BOM; aborting before sending."
}
Write-Host ""
Write-Host "    payload: $($bytes.Length) bytes, no BOM"

Write-Host ""
Write-Host "==> PATCH $rolloutUrl"
Write-Host "    body: $tmpFile"

$response = flagsmith api $rolloutUrl -X PATCH --input $tmpFile
if ($LASTEXITCODE -ne 0) {
    throw "PATCH failed with exit code $LASTEXITCODE. Response: $response"
}
Remove-Item $tmpFile -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "==> verifying"
$afterObj = flagsmith api $baseUrl | ConvertFrom-Json
$total = 0
foreach ($mv in $afterObj.experiment_rollout.multivariate_feature_state_values) {
    $total += $mv.percentage_allocation
    Write-Host ("    option {0} -> {1}%" -f $mv.multivariate_feature_option, $mv.percentage_allocation)
}
Write-Host ("    rollout {0}%, variants total {1}%, Control {2}%" -f `
        $afterObj.experiment_rollout.rollout_percentage, $total, (100 - $total))

if ($total -ge 100) {
    throw "Verification failed: variants still total $total%. Control will receive no traffic."
}

Write-Host ""
Write-Host "==> Control now receives $((100 - $total))% of the rollout cohort."
Write-Host "==> Next: seed traffic, then press Refresh on the experiment Results page."
