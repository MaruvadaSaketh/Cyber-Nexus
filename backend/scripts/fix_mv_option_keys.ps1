# Fixes the experiment arm labels so Flagsmith can compute "Winning variation",
# "Chance to be best" and "Lift vs control".
#
# Two problems this solves:
#   1. mv-option 36249 (predictive_ai) has key=null, so its 139 exposures have no
#      row to land in and render as "Collecting data...".
#   2. No arm is keyed "control". Flagsmith needs a designated control/baseline
#      to compute lift and win probability; without one inference stays null for
#      every arm no matter how much traffic arrives.
#
# rule_based is the baseline strategy (it is also the feature's default value),
# so mv-option 36248 is keyed "control". Its string_value stays "rule_based", so
# the flag still returns rule_based - only the experiment arm label changes.
#
# Run from PowerShell (NOT WSL bash - the flagsmith CLI is a Node shim that WSL
# cannot resolve: "exec: node: not found"):
#   powershell -NoProfile -ExecutionPolicy Bypass -File backend/scripts/fix_mv_option_keys.ps1
#
# Requires the Flagsmith CLI to be logged in: flagsmith login

$ErrorActionPreference = 'Stop'

$Project = 54475
$Feature = 299218

$Options = @(
    @{ Id = 36248; Value = 'rule_based';    Key = 'control';       Weight = 34 },
    @{ Id = 36249; Value = 'predictive_ai'; Key = 'predictive_ai'; Weight = 33 },
    @{ Id = 36250; Value = 'multi_agent';   Key = 'multi_agent';   Weight = 33 }
)

if (-not (Get-Command flagsmith -ErrorAction SilentlyContinue)) {
    throw "flagsmith CLI not found on PATH. Install with: npm i @flagsmith/cli -g"
}

foreach ($option in $Options) {
    Write-Host "==> mv-option $($option.Id): $($option.Value) ($($option.Weight)%) key=$($option.Key)"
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
foreach ($option in $Options) {
    $json = flagsmith api "api/v1/projects/$Project/features/$Feature/mv-options/$($option.Id)/" | ConvertFrom-Json
    Write-Host ("{0}  {1,-14} {2,5}%  key={3}" -f $json.id, $json.string_value, $json.default_percentage_allocation, $json.key)
}

Write-Host ""
Write-Host "==> next: press Refresh on the experiment Results page"
