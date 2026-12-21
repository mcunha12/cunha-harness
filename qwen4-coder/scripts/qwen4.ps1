<#
.SYNOPSIS
  Thin wrapper for the qwen4-coder skill. Delegates all arguments to the installed qwen4-llama engine controller.
#>
$ErrorActionPreference = "Stop"

$repoEngine = Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) "engines\qwen4-llama\scripts\qwen4-ctl.ps1"
$candidates = @(
  "C:\llm\qwen4\scripts\qwen4-ctl.ps1",
  $repoEngine
)

$ctl = $null
foreach ($c in $candidates) {
  if (Test-Path $c) { $ctl = $c; break }
}

if (-not $ctl) {
  throw "qwen4-ctl.ps1 not found. Expected at C:\llm\qwen4\scripts\qwen4-ctl.ps1 or $repoEngine"
}

& $ctl @args
exit $LASTEXITCODE
