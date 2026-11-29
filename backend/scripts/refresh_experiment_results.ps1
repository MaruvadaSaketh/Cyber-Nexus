$ErrorActionPreference = 'Continue'
$envKey = 'DrVj8YDbKH6WKebf7PBpty'
$expId  = '1520'
$base   = "api/v1/environments/$envKey/experiments/$expId"
$outDir = Join-Path $PSScriptRoot '..\..\.tmp'
if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir | Out-Null }

Write-Output "== waiting for rate limit =="
Start-Sleep -Seconds 300

Write-Output "== POST refresh =="
$refresh = flagsmith api "$base/results/refresh/" -X POST 2>&1
Write-Output $refresh

Write-Output "== waiting for warehouse =="
Start-Sleep -Seconds 90

Write-Output "== GET results =="
$results = flagsmith api "$base/results/" 2>&1
$resultsPath = Join-Path $outDir 'experiment_1520_results.json'
$results | Out-File -FilePath $resultsPath -Encoding utf8
Write-Output "saved: $resultsPath"
Write-Output $results
