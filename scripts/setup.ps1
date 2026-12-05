<#
.SYNOPSIS
  Idempotent, no-admin setup for Offer Ready on native Windows.

.DESCRIPTION
  Prints one check per item. Safe to run twice: the second run changes nothing.
  It never prints the API key.

  - Python venv in .venv and pip install -r requirements.txt (pandoc comes from pypandoc_binary).
  - Copies config/codex-worker.toml to ~/.codex/offer-ready-worker.config.toml (Codex's per-profile file).
  - Logs Codex in with OPENAI_API_KEY from .env, only if `codex login status` fails.
  - Reports versions of herdr, claude, codex, node, python, pandoc, and how to install what's missing.
#>
param([switch]$Help)

if ($Help) { Get-Help $MyInvocation.MyCommand.Path -Detailed; exit 0 }

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot
$failures = 0

function Write-Check([string]$name, [string]$state, [string]$detail = '') {
    Write-Host ("[{0,-7}] {1} {2}" -f $state, $name, $detail)
}

# 1. Python venv
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (Test-Path $venvPython) {
    Write-Check 'venv' 'ok' '.venv exists'
} else {
    python -m venv .venv
    Write-Check 'venv' 'created' '.venv'
}

# 2. Python packages: only install when something in requirements.txt is missing.
$missing = & $venvPython -c "import importlib.util as u; mods=['openai','yaml','pytest','pypdf','docx','dotenv','pypandoc']; print(' '.join(m for m in mods if u.find_spec(m) is None))"
if ([string]::IsNullOrWhiteSpace($missing)) {
    Write-Check 'pip' 'ok' 'requirements satisfied'
} else {
    & $venvPython -m pip install -q -r requirements.txt
    Write-Check 'pip' 'installed' $missing
}

# 3. Web dependencies
if (Test-Path (Join-Path $repoRoot 'web\package.json')) {
    if (Test-Path (Join-Path $repoRoot 'web\node_modules')) {
        Write-Check 'npm' 'ok' 'web/node_modules exists'
    } else {
        Push-Location web; npm install --silent; Pop-Location
        Write-Check 'npm' 'installed' 'web/node_modules'
    }
}

# 4. Codex profile. Codex 0.17x reads each profile from its own file (~/.codex/<name>.config.toml)
#    and refuses --profile while config.toml still holds a legacy [profiles.<name>] table.
$codexDir = Join-Path $HOME '.codex'
$codexConfig = Join-Path $codexDir 'config.toml'
$profileFile = Join-Path $codexDir 'offer-ready-worker.config.toml'
$profileText = Get-Content (Join-Path $repoRoot 'config\codex-worker.toml') -Raw
New-Item -ItemType Directory -Force $codexDir | Out-Null
$current = if (Test-Path $profileFile) { Get-Content $profileFile -Raw } else { $null }
if ($current -eq $profileText) {
    Write-Check 'codex profile' 'ok' $profileFile
} else {
    [System.IO.File]::WriteAllText($profileFile, $profileText)
    Write-Check 'codex profile' 'written' $profileFile
}
if ((Test-Path $codexConfig) -and ((Get-Content $codexConfig -Raw) -match '(?m)^\[profiles\.offer-ready-worker\]')) {
    Write-Check 'codex profile' 'ACTION' "remove the old [profiles.offer-ready-worker] table from $codexConfig (Codex refuses --profile while it is there)"
}

# 5. Codex login, only if needed. The key goes through stdin, never the console.
if (Get-Command codex -ErrorAction SilentlyContinue) {
    # cmd swallows codex's stderr; PowerShell 5.1 would turn it into a terminating error under Stop.
    cmd /c "codex login status >nul 2>&1"
    if ($LASTEXITCODE -eq 0) {
        Write-Check 'codex login' 'ok'
    } else {
        $keyLine = Get-Content .env -ErrorAction SilentlyContinue | Where-Object { $_ -match '^OPENAI_API_KEY=' } | Select-Object -First 1
        if ($keyLine) {
            ($keyLine -replace '^OPENAI_API_KEY=', '') | cmd /c "codex login --with-api-key >nul 2>&1"
            Write-Check 'codex login' 'done'
        } else {
            Write-Check 'codex login' 'MISSING' 'add OPENAI_API_KEY to .env and rerun'
            $failures++
        }
    }
}

# 6. Tool versions. Herdr: the desktop app ships hc + herdr-app (not on PATH); the older CLI is `herdr`.
$hc = Join-Path $env:LOCALAPPDATA 'Programs\herdr-core\hc.exe'
$herdrApp = Join-Path $env:LOCALAPPDATA 'Programs\herdr-app\herdr-app.exe'
if ((Test-Path $hc) -and (Test-Path $herdrApp)) {
    Write-Check 'herdr' 'ok' ("desktop app, " + (& $hc --version | Select-Object -First 1))
} elseif (Get-Command herdr -ErrorAction SilentlyContinue) {
    Write-Check 'herdr' 'ok' ("CLI " + (& herdr --version 2>$null | Select-Object -First 1))
} else {
    Write-Check 'herdr' 'MISSING' 'install the Herdr app from https://herdr.dev'
}
$tools = [ordered]@{
    'claude' = 'npm i -g @anthropic-ai/claude-code   (then run `claude` once to log in)'
    'codex'  = 'npm i -g @openai/codex'
    'node'   = 'https://nodejs.org (LTS)'
}
foreach ($tool in $tools.Keys) {
    $command = Get-Command $tool -ErrorAction SilentlyContinue
    if ($command) {
        $version = (& $tool --version 2>$null | Select-Object -First 1)
        Write-Check $tool 'ok' $version
    } else {
        Write-Check $tool 'MISSING' ("install: " + $tools[$tool])
    }
}
Write-Check 'python' 'ok' (& $venvPython --version)
Write-Check 'pandoc' 'ok' (& $venvPython -c "import pypandoc; print('pandoc', pypandoc.get_pandoc_version())")

exit $failures
