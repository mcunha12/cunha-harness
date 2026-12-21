<#
.SYNOPSIS
  On-demand lifecycle and inference controller for the local Qwen4-35B-A3B llama.cpp engine.
.DESCRIPTION
  Commands:
    start   Starts llama-server with hardware-tuned flags (auto-detects 32GB vs 48GB+ RAM).
    stop    Stops llama-server cleanly and frees 100% of VRAM and RAM.
    status  Shows server state, PID, health, and active hardware profile.
    ask     Sends a coding/chat prompt to the local OpenAI-compatible API.
    bench   Runs llama-bench across -ncmoe values to calibrate GPU/CPU MoE split.
#>
[CmdletBinding()]
param(
  [Parameter(Position = 0, Mandatory = $true)]
  [ValidateSet("start", "stop", "status", "ask", "bench")]
  [string]$Action,

  [string]$ConfigPath = "",
  [ValidateSet("auto", "32gb", "48gb")]
  [string]$Profile = "auto",
  [int]$CtxSize = 0,
  [int]$Ncmoe = -1,
  [switch]$Wait,
  [int]$TimeoutSec = 180,

  # Inference options (for 'ask')
  [string]$Prompt = "",
  [string]$PromptFile = "",
  [string]$System = "You are Qwen4, an expert software engineer. Produce clean, minimal, production-ready code with no fluff.",
  [ValidateSet("off", "on")]
  [string]$Thinking = "off",
  [ValidateSet("low", "medium", "high")]
  [string]$Effort = "low",
  [int]$MaxTokens = 4096,
  [switch]$AutoLifecycle,
  [switch]$Json
)

$ErrorActionPreference = "Stop"

# Resolve config.json (next to parent of scripts/, or C:\llm\qwen4\config.json)
if (-not $ConfigPath) {
  $candidates = @(
    (Join-Path (Split-Path $PSScriptRoot -Parent) "config.json"),
    "C:\llm\qwen4\config.json"
  )
  foreach ($c in $candidates) {
    if (Test-Path $c) { $ConfigPath = $c; break }
  }
}
if (-not $ConfigPath -or -not (Test-Path $ConfigPath)) {
  throw "config.json not found. Pass -ConfigPath or place it in C:\llm\qwen4\config.json"
}

$cfg = Get-Content $ConfigPath -Raw | ConvertFrom-Json
$binDir     = $cfg.paths.bin_dir
$modelsDir  = $cfg.paths.models_dir
$runtimeDir = $cfg.paths.runtime_dir
$serverExe  = Join-Path $binDir "llama-server.exe"
$benchExe   = Join-Path $binDir "llama-bench.exe"
$modelPath  = Join-Path $modelsDir $cfg.model.main_file
$pidFile    = Join-Path $runtimeDir "server.pid"
$logFile    = Join-Path $runtimeDir "server.log"
$errFile    = Join-Path $runtimeDir "server.err.log"
$baseUrl    = "http://$($cfg.server.host):$($cfg.server.port)"

New-Item -ItemType Directory -Force -Path $runtimeDir | Out-Null

function Get-TotalRamGB {
  $os = Get-CimInstance Win32_OperatingSystem
  return [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
}

function Resolve-ProfileName([string]$Requested) {
  if ($Requested -ne "auto") { return $Requested }
  $ramGB = Get-TotalRamGB
  if ($ramGB -ge 44) { return "48gb" }
  return "32gb"
}

function Test-ServerHealth {
  try {
    $resp = Invoke-RestMethod -Uri "$baseUrl/health" -TimeoutSec 2 -ErrorAction Stop
    return ($resp.status -eq "ok")
  } catch {
    return $false
  }
}

function Get-RunningServerPid {
  if (Test-Path $pidFile) {
    $raw = (Get-Content $pidFile -Raw).Trim()
    if ($raw -match "^\d+$") {
      $proc = Get-Process -Id ([int]$raw) -ErrorAction SilentlyContinue
      if ($proc -and $proc.ProcessName -like "llama-server*") {
        return $proc.Id
      }
    }
  }
  # Fallback: check listener on configured port
  $conn = Get-NetTCPConnection -LocalPort $cfg.server.port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($conn) { return $conn.OwningProcess }
  return $null
}

function Start-QwenServer {
  $existingPid = Get-RunningServerPid
  if ($existingPid) {
    if (Test-ServerHealth) {
      Write-Host "[qwen4] Already running and healthy (PID $existingPid, $baseUrl)"
      return
    }
    Write-Host "[qwen4] Process $existingPid exists but not healthy yet; waiting..."
  } else {
    if (-not (Test-Path $serverExe)) { throw "llama-server.exe not found at $serverExe" }
    if (-not (Test-Path $modelPath)) { throw "Model file not found at $modelPath" }

    $profName = Resolve-ProfileName $Profile
    $prof = $cfg.profiles.$profName
    $ctx  = if ($CtxSize -gt 0) { $CtxSize } else { [int]$prof.ctx_size }
    $cm   = if ($Ncmoe -ge 0) { $Ncmoe } else { [int]$prof.ncmoe }

    $argList = @(
      "-m", $modelPath,
      "--alias", $cfg.server.alias,
      "--host", $cfg.server.host,
      "--port", "$($cfg.server.port)",
      "-ngl", "$($prof.ngl)",
      "-ncmoe", "$cm",
      "-c", "$ctx",
      "-t", "$($prof.threads)",
      "-tb", "$($prof.threads_batch)",
      "-b", "$($prof.batch_size)",
      "-ub", "$($prof.ubatch_size)",
      "-fa", "$($prof.flash_attn)",
      "-ctk", "$($prof.cache_type_k)",
      "-ctv", "$($prof.cache_type_v)",
      "--jinja",
      "--spec-type", "$($prof.spec_type)",
      "--spec-draft-n-max", "$($prof.spec_draft_n_max)",
      "--reasoning", "auto",
      "--no-webui"
    )

    foreach ($ot in $prof.override_tensors) {
      $argList += @("-ot", $ot)
    }

    Write-Host "[qwen4] Starting profile='$profName' (RAM=$(Get-TotalRamGB)GB, ctx=$ctx, ncmoe=$cm, mtp=$($prof.spec_draft_n_max))..."
    $proc = Start-Process -FilePath $serverExe `
      -ArgumentList $argList `
      -WorkingDirectory $binDir `
      -RedirectStandardOutput $logFile `
      -RedirectStandardError $errFile `
      -WindowStyle Hidden `
      -PassThru

    Set-Content -Path $pidFile -Value $proc.Id -Encoding ASCII
    Write-Host "[qwen4] Launched PID $($proc.Id) on $baseUrl"
  }

  if ($Wait) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
      if (Test-ServerHealth) {
        Write-Host "[qwen4] Ready! ($baseUrl/v1)"
        return
      }
      $p = Get-RunningServerPid
      if (-not $p) {
        $tail = if (Test-Path $errFile) { (Get-Content $errFile -Tail 25) -join "`n" } else { "" }
        throw "llama-server exited prematurely during startup.`n$tail"
      }
      Start-Sleep -Milliseconds 1000
    }
    throw "Timed out after ${TimeoutSec}s waiting for $baseUrl/health"
  }
}

function Stop-QwenServer {
  $stopped = $false
  $runningPid = Get-RunningServerPid
  if ($runningPid) {
    Stop-Process -Id $runningPid -Force -ErrorAction SilentlyContinue
    $stopped = $true
  }
  # Ensure no stray llama-server from our binDir remains
  Get-Process -Name "llama-server" -ErrorAction SilentlyContinue | Where-Object {
    try { $_.Path -eq $serverExe } catch { $false }
  } | ForEach-Object {
    Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
    $stopped = $true
  }
  if (Test-Path $pidFile) { Remove-Item $pidFile -Force -ErrorAction SilentlyContinue }
  if ($stopped) {
    Start-Sleep -Milliseconds 500
    Write-Host "[qwen4] Stopped cleanly. VRAM and RAM freed."
  } else {
    Write-Host "[qwen4] Not running."
  }
}

function Show-Status {
  $runningPid = Get-RunningServerPid
  $healthy = if ($runningPid) { Test-ServerHealth } else { $false }
  $ramGB = Get-TotalRamGB
  $profName = Resolve-ProfileName $Profile
  $memMB = $null
  if ($runningPid) {
    $p = Get-Process -Id $runningPid -ErrorAction SilentlyContinue
    if ($p) { $memMB = [math]::Round($p.WorkingSet64 / 1MB, 0) }
  }
  $obj = [PSCustomObject]@{
    running     = [bool]$runningPid
    healthy     = $healthy
    pid         = $runningPid
    url         = "$baseUrl/v1"
    model       = $cfg.server.alias
    profile     = $profName
    systemRamGB = $ramGB
    processRamMB = $memMB
  }
  if ($Json) { $obj | ConvertTo-Json -Compress } else { $obj | Format-List }
}

function Invoke-Ask {
  if ($PromptFile) {
    if (-not (Test-Path $PromptFile)) { throw "PromptFile not found: $PromptFile" }
    $Prompt = Get-Content $PromptFile -Raw -Encoding UTF8
  }
  if (-not $Prompt) { throw "Provide -Prompt or -PromptFile" }

  $startedByMe = $false
  if (-not (Test-ServerHealth)) {
    if ($AutoLifecycle) {
      $Wait = $true
      Start-QwenServer
      $startedByMe = $true
    } else {
      throw "Qwen4 server is not running. Start it with: qwen4-ctl.ps1 start -Wait (or pass -AutoLifecycle)"
    }
  }

  try {
    $samp = if ($Thinking -eq "on") { $cfg.sampling.thinking } else { $cfg.sampling.coding_fast }
    $bodyObj = [ordered]@{
      model = $cfg.server.alias
      messages = @(
        @{ role = "system"; content = $System },
        @{ role = "user";   content = $Prompt }
      )
      max_tokens       = $MaxTokens
      temperature      = $samp.temperature
      top_p            = $samp.top_p
      top_k            = $samp.top_k
      min_p            = $samp.min_p
      presence_penalty = $samp.presence_penalty
      chat_template_kwargs = @{
        enable_thinking = ($Thinking -eq "on")
      }
    }
    if ($Thinking -eq "on") {
      $bodyObj["reasoning_effort"] = $Effort
    }

    $jsonBody = $bodyObj | ConvertTo-Json -Depth 6
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($jsonBody)
    $resp = Invoke-RestMethod -Uri "$baseUrl/v1/chat/completions" `
      -Method Post `
      -ContentType "application/json; charset=utf-8" `
      -Body $bytes `
      -TimeoutSec 600

    if ($Json) {
      $resp | ConvertTo-Json -Depth 8
    } else {
      $msg = $resp.choices[0].message.content
      Write-Output $msg
      if ($resp.timings) {
        $pp = [math]::Round($resp.timings.prompt_per_second, 1)
        $tg = [math]::Round($resp.timings.predicted_per_second, 1)
        [Console]::Error.WriteLine("[qwen4] prompt=${pp} t/s | gen=${tg} t/s | tokens=$($resp.usage.completion_tokens)")
      }
    }
  } finally {
    if ($startedByMe) {
      Stop-QwenServer
    }
  }
}

function Invoke-Bench {
  if (-not (Test-Path $benchExe)) { throw "llama-bench.exe not found at $benchExe" }
  if (-not (Test-Path $modelPath)) { throw "Model not found at $modelPath" }
  if (Get-RunningServerPid) {
    Write-Host "[qwen4] Stopping running server before benchmark..."
    Stop-QwenServer
  }
  Write-Host "=== Running llama-bench sweep on RX 6750 XT + Ryzen 7 5700X ===" -ForegroundColor Cyan
  & $benchExe -m $modelPath -ngl 999 -t 8 -fa 1 -ot "per_layer_token_embd=CPU" -p 512 -n 128 -r 2
}

switch ($Action) {
  "start"  { Start-QwenServer }
  "stop"   { Stop-QwenServer }
  "status" { Show-Status }
  "ask"    { Invoke-Ask }
  "bench"  { Invoke-Bench }
}
