# VoicePilot AI – one-command start on Windows (PowerShell).
# First run creates a Python virtual environment and installs dependencies.
# The React UI is already pre-built in frontend/dist, so Node.js is NOT required to run.
#   ./start.ps1           normal local run
#   ./start.ps1 -Public   public-demo safeguards on (simulated delivery, rate limits, auto reset) –
#                         use this when sharing your PC through a free Cloudflare tunnel.
param([switch]$Public)
$ErrorActionPreference = "Stop"
if ($Public) { $env:PUBLIC_DEMO = "true"; Write-Host "Public demo mode ON" -ForegroundColor Yellow }
Set-Location "$PSScriptRoot\backend"
if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3 -m venv .venv } else { python -m venv .venv }
    .\.venv\Scripts\python.exe -m pip install --upgrade pip
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
}
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike "127.*" -and $_.PrefixOrigin -ne "WellKnown" } | Select-Object -First 1).IPAddress
Write-Host ""
Write-Host "Desktop : http://localhost:8000" -ForegroundColor Green
Write-Host "Phone   : http://$($ip):8000   (same Wi-Fi; for the microphone use an HTTPS link - see guide)" -ForegroundColor Green
if ($Public) { Write-Host "Public  : in a 2nd window run  cloudflared tunnel --url http://localhost:8000  and share the https link" -ForegroundColor Yellow }
Write-Host ""
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
