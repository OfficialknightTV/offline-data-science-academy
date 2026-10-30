param(
    [string]$AcademyRoot = (Resolve-Path (Join-Path $PSScriptRoot ".."))
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $AcademyRoot

Write-Host "Offline Data Science Academy installation check"
Write-Host "Folder: $AcademyRoot"

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Error "Python was not found. Install Python 3.10 or later, enable Add Python to PATH, then reopen PowerShell."
}

$version = & python --version 2>&1
Write-Host "Python: $version"
$versionText = ($version -replace '[^0-9.]', '')
try { $pythonVersion = [version]$versionText } catch { Write-Error "Could not parse the Python version reported by the interpreter: $version" }
if ($pythonVersion -lt [version]'3.10') {
    Write-Error "Python 3.10 or later is required. Found $pythonVersion."
}

$required = @("backend\app.py", "frontend\index.html", "content\curriculum\curriculum.json", "scripts\academy_health.py")
foreach ($relative in $required) {
    if (-not (Test-Path -LiteralPath (Join-Path $AcademyRoot $relative) -PathType Leaf)) {
        Write-Error "Missing required Academy file: $relative"
    }
}

& python scripts\academy_health.py
if ($LASTEXITCODE -ne 0) {
    Write-Error "Academy health checks failed. Fix the reported issue before starting the learner server."
}

Write-Host "INSTALLATION CHECK: OK"
Write-Host "Start with: python -m backend.app"
Write-Host "Then open: http://127.0.0.1:8000"
