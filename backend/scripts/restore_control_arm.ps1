# Restores traffic to the experiment's Control (baseline) arm.
#
# Confirmed cause: experiment_rollout allocates 34 + 33 + 33 = 100% across the
# three multivariate options, leaving 0% headroom for the feature's
# initial_value bucket. That bucket is what the dashboard's Control row
# measures, which is why Control renders as:
#     Control   —   —   Baseline   Baseline   —
#
# Evidence:
#   * at 04:56Z the rollout allocated 25/25/25 (75%) and the results payload
#     contained a `control` arm (n=1)
#   * after allocations were raised to 100% the `control` arm disappeared from
#     the payload entirely and Control shows no exposures
#
# This sets the duplicate rule_based option (36248) to 0% and splits the two
# real treatment options 33/33, leaving 34% for Control:
#     Control     rule_based     34%   (feature initial_value)
#     Variant_1   predictive_ai  33%
#     Variant_2   multi_agent    33%
#     Variant_3   rule_based      0%   (duplicate of Control, retired)
#
# Run from PowerShell (NOT WSL bash - the flagsmith CLI is a Node shim that WSL
# cannot resolve: "exec: node: not found"):
#   powershell -NoProfile -ExecutionPolicy Bypass -File backend/scripts/restore_control_arm.ps1
#
# Requires the Flagsmith CLI to be logged in: flagsmith login

$ErrorActionPreference = 'Stop'

$Project = 54475
$Feature = 299218

$Options = @(
    @{ Id = 36248; Value = 'rule_based';    Key = 'rule_based';    Weight = 0 },
    @{ Id = 36249; Value = 'predictive_ai'; Key = 'predictive_ai'; Weight = 33 },
    @{ Id = 36250; Value = 'multi_agent';   Key = 'multi_agent';   Weight = 33 }
)

if (-not (Get-Command flagsmith -ErrorAction SilentlyContinue)) {
    throw "flagsmith CLI not found on PATH. Install with: npm i @flagsmith/cli -g"
}

foreach ($option in $Options) {
    Write-Host "==> mv-option $($option.Id): $($option.Value) -> $($option.Weight)%"
    flagsmith api "api/v1/projects/$Project/features/$Feature/mv-options/$($option.Id)/" `
        -X PUT `
        -F feature=$Feature `
        -F type=unicode `
        -F string_value=$($option.Value) `
        -F default_percentage_allocation=$($option.Weight) `
        -F key=$($option.Key)
    if ($LASTEXITCODE -ne 0) {
        throw "PUT failed for mv-option $($option.Id) with exit code $LASTEXITCODE"
    }
    Write-Host ""
}

Write-Host "==> verifying"
$total = 0
foreach ($option in $Options) {
    $json = flagsmith api "api/v1/projects/$Project/features/$Feature/mv-options/$($option.Id)/" | ConvertFrom-Json
    Write-Host ("{0}  {1,-14} {2,5}%  key={3}" -f $json.id, $json.string_value, $json.default_percentage_allocation, $json.key)
    $total += $json.default_percentage_allocation
}

Write-Host ""
Write-Host "==> allocated $total%, Control headroom $((100 - $total))%"
Write-Host "==> next: seed traffic, then press Refresh on the experiment Results page"
