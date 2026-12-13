<#
.SYNOPSIS
    Refresh the app's data: ingest the latest games, rebuild, check, and propose the new app tables
    in a pull request.

.DESCRIPTION
    Steps, each stopping the script on failure:
      1. start from an up-to-date, clean `main`;
      2. `ingest` (only missing or stale data: the current season), `build`, `check`;
      3. if `app/data/` changed, commit ONLY `app/data/` on a `data/refresh-YYYY-MM-DD` branch,
         push it and open a pull request (never merged here: the owner merges it);
      4. come back to `main`.
    Pushing that branch is the standing authorization recorded in CLAUDE.md (decision #32): it is
    limited to this script and to `app/data/`.

    Run it from the repository root:
        powershell -ExecutionPolicy Bypass -File scripts/refresh_data.ps1
    Use -NoPublish to refresh in place (current branch, no pull, no branch, no pull request): for
    testing the data steps only.

    The last line printed is always `RESULT: <status> | <detail>` for whoever runs the script.
#>
param(
    [switch]$NoPublish
)

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)

# Windows machine notes (CLAUDE.md): uv folders outside AppData; tools on the PATH.
$env:UV_PYTHON_INSTALL_DIR = "$env:USERPROFILE\.uv\python"
$env:UV_CACHE_DIR = "$env:USERPROFILE\.uv\cache"
$env:Path = [System.Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
    [System.Environment]::GetEnvironmentVariable('Path', 'User')

function Write-Result([string]$Status, [string]$Detail) {
    Write-Output "RESULT: $Status | $Detail"
}

function Invoke-Step([string]$Name, [scriptblock]$Command) {
    Write-Output "== $Name"
    & $Command
    if ($LASTEXITCODE -ne 0) {
        Write-Result 'FAILED' "$Name exited with code $LASTEXITCODE"
        exit 1
    }
}

# 1. Clean, up-to-date main. Never touch someone's work in progress.
if (-not $NoPublish) {
    if (git status --porcelain) {
        Write-Result 'SKIPPED' 'the working tree has uncommitted changes; nothing was run'
        exit 1
    }
    Invoke-Step 'switch to main' { git switch --quiet main }
    Invoke-Step 'pull main' { git pull --quiet --ff-only }
}

# 2. Refresh the data.
Invoke-Step 'ingest' { uv run nba-identity-lab ingest }
Invoke-Step 'build' { uv run nba-identity-lab build }
Invoke-Step 'check' { uv run nba-identity-lab check }

# 3. Anything new for the app?
$changed = git status --porcelain -- app/data
if (-not $changed) {
    Write-Result 'UP-TO-DATE' 'no new data for the app'
    exit 0
}
$snapshot = (uv run python -c "import pandas as pd; print(pd.read_parquet('app/data/teams.parquet').snapshot_date.max().date())").Trim()
if ($NoPublish) {
    Write-Result 'REFRESHED-LOCALLY' "app data as of $snapshot; not published (-NoPublish)"
    exit 0
}

$branch = "data/refresh-$(Get-Date -Format 'yyyy-MM-dd')"
Invoke-Step 'create branch' { git switch --quiet -c $branch }
Invoke-Step 'stage app data' { git add -- app/data }
$message = "Refresh app data (stats as of $snapshot)`n`nAutomated refresh: ingest, build and checks passed.`n`nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
Invoke-Step 'commit' { git commit --quiet -m $message }
Invoke-Step 'push' { git push --quiet -u origin $branch }
$body = "Automated data refresh: statistics as of **$snapshot**.`n`n- ``ingest``, ``build`` and ``check`` passed (no failed data check).`n- Only ``app/data/`` changes; merge to update the live app.`n`nGenerated with [Claude Code](https://claude.com/claude-code)"
$url = gh pr create --base main --head $branch --title "Refresh app data (stats as of $snapshot)" --body $body
if ($LASTEXITCODE -ne 0) {
    Write-Result 'FAILED' "pull request not created for branch $branch"
    exit 1
}
Invoke-Step 'back to main' { git switch --quiet main }
Write-Result 'PR-OPENED' "$url (stats as of $snapshot)"
