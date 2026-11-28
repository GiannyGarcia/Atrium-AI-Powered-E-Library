# Keeps the local Atrium website and API running. Safe to start more than once.
$ErrorActionPreference = "Continue"
$atrium = Split-Path $PSScriptRoot -Parent
$api = Join-Path $atrium "api"
$web = Join-Path $atrium "web"
$logDir = Join-Path $env:LOCALAPPDATA "Atrium"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir "local.log"

function Write-Log($message) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $message" | Add-Content -Path $log
}

$createdNew = $false
$mutex = New-Object System.Threading.Mutex($true, "Local\AtriumKeepAlive", [ref]$createdNew)
if (-not $createdNew) {
    Write-Log "watcher already running"
    exit 0
}

function Test-Listening([int]$port) {
    $matches = netstat -ano | Select-String -Pattern ":$port\s+.*LISTENING"
    return [bool]$matches
}

function Start-Api {
    $python = Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"
    if (-not (Test-Path $python)) { $python = "python" }
    Write-Log "starting API"
    Start-Process -FilePath $python -ArgumentList @("-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8000") -WorkingDirectory $api -WindowStyle Hidden
}

function Start-Web {
    $npm = (Get-Command npm.cmd -ErrorAction SilentlyContinue).Source
    if (-not $npm) { $npm = "npm.cmd" }
    Write-Log "starting website"
    Start-Process -FilePath $npm -ArgumentList @("run", "dev") -WorkingDirectory $web -WindowStyle Hidden
}

Write-Log "watcher started"
while ($true) {
    if (-not (Test-Listening 8000)) { Start-Api }
    if (-not (Test-Listening 5173)) { Start-Web }
    Start-Sleep -Seconds 8
}
