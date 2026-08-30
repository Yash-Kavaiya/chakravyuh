# Local review without Docker.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "Scorer  http://127.0.0.1:8080/healthz"
Write-Host "Console http://127.0.0.1:5173/"
