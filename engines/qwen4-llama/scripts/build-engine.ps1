<#
.SYNOPSIS
  Compiles llama.cpp from source tuned for AMD Ryzen 7 5700X (Zen 3) + AMD Radeon RX 6750 XT (Vulkan).
.EXAMPLE
  .\build-engine.ps1
  .\build-engine.ps1 -InstallDeps -Clean
#>
param(
  [string]$BaseDir = "C:\llm\qwen4",
  [switch]$InstallDeps,
  [switch]$Clean
)

$ErrorActionPreference = "Stop"

if ($InstallDeps) {
  $pkgs = @(
    "Kitware.CMake",
    "Ninja-build.Ninja",
    "BrechtSanders.WinLibs.POSIX.UCRT",
    "KhronosGroup.VulkanSDK",
    "aria2.aria2"
  )
  foreach ($p in $pkgs) {
    Write-Host "=== Installing $p ===" -ForegroundColor Cyan
    winget install --id $p --exact --silent --accept-package-agreements --accept-source-agreements
  }
}

$env:PATH = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")

$git = "C:\Program Files\Git\cmd\git.exe"
if (-not (Test-Path $git)) { $git = (Get-Command git).Source }

$kitwarePkg = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Kitware.CMake*" -Directory -ErrorAction SilentlyContinue | Select-Object -First 1
if ($kitwarePkg) {
  $cmakeExe = (Get-ChildItem $kitwarePkg.FullName -Recurse -Filter "cmake.exe" | Select-Object -First 1).FullName
  $cmakeBinDir = Split-Path $cmakeExe
} else {
  $cmakeExe = (Get-Command cmake).Source
  $cmakeBinDir = Split-Path $cmakeExe
}

$vk = Get-ChildItem "C:\VulkanSDK" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
if (-not $vk) { throw "Vulkan SDK not found in C:\VulkanSDK. Run with -InstallDeps." }
$env:VULKAN_SDK = $vk.FullName

$winlibs = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\BrechtSanders.WinLibs*" -Directory -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $winlibs) { throw "WinLibs MinGW-w64 UCRT not found. Run with -InstallDeps." }
$mingwBin = Join-Path $winlibs.FullName "mingw64\bin"

# Kitware CMake MUST precede MinGW so FetchContent uses Windows Schannel TLS
$env:PATH = "$cmakeBinDir;$($vk.FullName)\Bin;$mingwBin;$env:PATH"

$src   = Join-Path $BaseDir "src\llama.cpp"
$build = Join-Path $BaseDir "build"
$bin   = Join-Path $BaseDir "bin"
New-Item -ItemType Directory -Force -Path (Join-Path $BaseDir "src"), $build, $bin | Out-Null

if (-not (Test-Path (Join-Path $src ".git"))) {
  Write-Host "=== Cloning ggml-org/llama.cpp ===" -ForegroundColor Cyan
  & $git clone --depth 1 https://github.com/ggml-org/llama.cpp.git $src
} else {
  Write-Host "=== Updating ggml-org/llama.cpp ===" -ForegroundColor Cyan
  & $git -C $src pull --ff-only
}

if ($Clean -and (Test-Path $build)) {
  Remove-Item -Recurse -Force $build
}

Write-Host "=== Configuring CMake (Zen 3 + Vulkan + OpenMP) ===" -ForegroundColor Cyan
& $cmakeExe -S $src -B $build -G Ninja `
  -DCMAKE_BUILD_TYPE=Release `
  -DCMAKE_C_COMPILER="$mingwBin\gcc.exe" `
  -DCMAKE_CXX_COMPILER="$mingwBin\g++.exe" `
  -DCMAKE_C_FLAGS_RELEASE="-O3 -march=znver3 -mtune=znver3 -Wa,-muse-unaligned-vector-move -D_WIN32_WINNT=0x0A00 -DNTDDI_VERSION=0x0A000000 -DNDEBUG" `
  -DCMAKE_CXX_FLAGS_RELEASE="-O3 -march=znver3 -mtune=znver3 -Wa,-muse-unaligned-vector-move -D_WIN32_WINNT=0x0A00 -DNTDDI_VERSION=0x0A000000 -DNDEBUG" `
  -DGGML_VULKAN=ON `
  -DGGML_NATIVE=ON `
  -DGGML_LTO=OFF `
  -DGGML_OPENMP=ON `
  -DLLAMA_CURL=OFF `
  -DLLAMA_BUILD_TESTS=OFF `
  -DLLAMA_BUILD_EXAMPLES=OFF `
  -DLLAMA_BUILD_SERVER=ON `
  -DLLAMA_BUILD_TOOLS=ON

if ($LASTEXITCODE -ne 0) { throw "CMake configure failed ($LASTEXITCODE)" }

Write-Host "=== Building llama-server, llama-bench, llama-cli ===" -ForegroundColor Cyan
& $cmakeExe --build $build --config Release --target llama-server llama-bench llama-cli -j 12
if ($LASTEXITCODE -ne 0) { throw "CMake build failed ($LASTEXITCODE)" }

Write-Host "=== Installing binaries and runtime DLLs to $bin ===" -ForegroundColor Cyan
Copy-Item (Join-Path $build "bin\*") $bin -Force
foreach ($dll in @("libgcc_s_seh-1.dll", "libstdc++-6.dll", "libwinpthread-1.dll", "libgomp-1.dll", "libdl.dll")) {
  $p = Join-Path $mingwBin $dll
  if (Test-Path $p) { Copy-Item $p $bin -Force }
}

& (Join-Path $bin "llama-server.exe") --version
& (Join-Path $bin "llama-server.exe") --list-devices
