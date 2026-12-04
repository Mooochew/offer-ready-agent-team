<#
.SYNOPSIS
  Idempotent, no-admin setup for Offer Ready on native Windows.

.DESCRIPTION
  Prints one check per item. Safe to run twice: the second run changes nothing.
  It never prints the API key.

  - Python venv in .venv and pip install -r requirements.txt (pandoc comes from pypandoc_binary).
  - Merges config/codex-worker.toml into ~/.codex/config.toml without clobbering other settings.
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

# 4. Codex profile merge (keeps every other line of the user's config).
$codexDir = Join-Path $HOME '.codex'
$codexConfig = Join-Path $codexDir 'config.toml'
$profileText = Get-Content (Join-Path $repoRoot 'config\codex-worker.toml') -Raw
$existing = if (Test-Path $codexConfig) { Get-Content $codexConfig -Raw } else { '' }
if ($existing -match '\[profiles\.offer-ready-worker\]') {
    Write-Check 'codex profile' 'ok' 'offer-ready-worker present'
} else {
    New-Item -ItemType Directory -Force $codexDir | Out-Null
    Add-Content -Path $codexConfig -Value ("`n" + $profileText) -Encoding utf8
    Write-Check 'codex profile' 'merged' $codexConfig
}

# 5. Codex login, only if needed. The key goes through stdin, never the console.
if (Get-Command codex -ErrorAction SilentlyContinue) {
    codex login status *> $null
    if ($LASTEXITCODE -eq 0) {
        Write-Check 'codex login' 'ok'
    } else {
        $keyLine = Get-Content .env -ErrorAction SilentlyContinue | Where-Object { $_ -match '^OPENAI_API_KEY=' } | Select-Object -First 1
        if ($keyLine) {
            ($keyLine -replace '^OPENAI_API_KEY=', '') | codex login --with-api-key *> $null
            Write-Check 'codex login' 'done'
        } else {
            Write-Check 'codex login' 'MISSING' 'add OPENAI_API_KEY to .env and rerun'
            $failures++
        }
    }
}

# 6. Tool versions
$tools = [ordered]@{
    'herdr'  = 'powershell -ExecutionPolicy Bypass -c "irm https://herdr.dev/install.ps1 | iex"'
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
