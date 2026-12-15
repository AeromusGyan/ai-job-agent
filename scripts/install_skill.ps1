# Installs the job-search-agent skill globally for both Antigravity and Claude Code on this machine.
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$SourceSkill = Join-Path $RepoRoot ".agents\skills\job-search-agent\SKILL.md"

if (-not (Test-Path $SourceSkill)) {
    throw "Source skill not found at $SourceSkill"
}

$Targets = @(
    (Join-Path $env:USERPROFILE ".gemini\config\skills\job-search-agent"),
    (Join-Path $env:USERPROFILE ".claude\skills\job-search-agent")
)

foreach ($dir in $Targets) {
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -Force $SourceSkill (Join-Path $dir "SKILL.md")
    Write-Host "Installed skill to: $dir\SKILL.md" -ForegroundColor Green
}

Write-Host "`nDone! Available in both Antigravity and Claude Code globally and in this workspace." -ForegroundColor Cyan
