<#
.SYNOPSIS
  Downloads Qwen4-35B-A3B GGUF (main weights + engram shard) via aria2c with resume support.
.EXAMPLE
  .\download-model.ps1
  .\download-model.ps1 -Quant UD-IQ3_XXS
#>
param(
  [string]$Quant = "UD-IQ4_XS",
  [string]$ModelsDir = "C:\llm\qwen4\models",
  [string]$Repo = "unsloth/Qwen4-35B-A3B-GGUF"
)

$ErrorActionPreference = "Stop"
$env:PATH = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")

if (-not (Get-Command aria2c -ErrorAction SilentlyContinue)) {
  throw "aria2c not found. Install via: winget install --id aria2.aria2 --exact"
}

New-Item -ItemType Directory -Force -Path $ModelsDir | Out-Null

$file1 = "Qwen4-35B-A3B-$Quant-00001-of-00002.gguf"
$file2 = "Qwen4-35B-A3B-$Quant-00002-of-00002.gguf"
$baseUrl = "https://huggingface.co/$Repo/resolve/main/$Quant"

foreach ($f in @($file1, $file2)) {
  Write-Host "=== Downloading $f ===" -ForegroundColor Cyan
  aria2c -x 16 -s 16 -k 4M -c --file-allocation=none --summary-interval=15 --console-log-level=notice `
    -d $ModelsDir -o $f "$baseUrl/$f"
  if ($LASTEXITCODE -ne 0) { throw "aria2c failed on $f ($LASTEXITCODE)" }
}

Get-ChildItem $ModelsDir -Filter "Qwen4-35B-A3B-$Quant*.gguf" |
  Select-Object Name, @{N='GB';E={[math]::Round($_.Length / 1GB, 2)}} |
  Format-Table -AutoSize
