# build.ps1 — assembles the v2.0.0 payload (39 effects: 34 helpers + 5 WASM),
# compiles the Material Design 3 Expressive wizard installer with Windows inbox
# .NET Framework csc.exe, and packages unified + manual-only release ZIPs.
param(
    [string]$Configuration = "Release",
    [string]$Version = "2.0.0"
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$suite = Split-Path -Parent $here
$mos = Split-Path -Parent $suite
$release = Join-Path $suite 'release'
$payload = Join-Path $here 'payload'
$stage = Join-Path $here 'stage'
$manifestPath = Join-Path $suite 'manifest.json'
$version = $Version

function Fail($message) {
    Write-Host "error: $message" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $manifestPath)) { Fail "missing manifest: $manifestPath" }
$manifest = Get-Content $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json

$variants = @('zh-zh', 'zh-en', 'en-zh', 'en-en')
$wasmEffects = @()
$helpers = @()

foreach ($e in $manifest.effects) {
    $root = Join-Path $mos ($e.repo -replace '/', '\')
    if ($e.type -eq 'wasm') {
        $wasmEffects += @{ Root = $root; File = $e.wasm }
    } else {
        $exe = "$($e.bin).exe"
        $helpers += @{ Src = (Join-Path $root "dist\$exe"); File = $exe }
    }
}

foreach ($v in $variants) {
    foreach ($e in $wasmEffects) {
        $src = Join-Path $e.Root "dist\$v\$($e.File)"
        if (-not (Test-Path $src)) { Fail "missing plugin build: $src" }
    }
}
foreach ($h in $helpers) {
    if (-not (Test-Path $h.Src)) { Fail "missing helper build: $($h.Src)" }
}

$script = Join-Path $mos '形变\mos_液态\mos_雨滴\tools\mos-load-helpers.jsx'
if (-not (Test-Path $script)) { $script = Join-Path $mos 'vfx\mos_灯光混合\tools\mos-load-helpers.jsx' }
if (-not (Test-Path $script)) { Fail "missing startup script: $script" }

$looksJsx = Join-Path $mos '调色\mos_looks\editor\mos_looks_editor.jsx'
$depthWorker = Join-Path $mos 'vfx\mos_光影重构\tools\mos_depth_worker.py'
if (-not (Test-Path $looksJsx)) { Fail "missing companion script: $looksJsx" }
if (-not (Test-Path $depthWorker)) { Fail "missing AI depth worker: $depthWorker" }

$manualZh = Join-Path $suite 'docs\zh\安装说明.md'
$manualEn = Join-Path $suite 'docs\en\Install-Guide.md'
if (-not (Test-Path $manualZh)) { Fail "missing manual: $manualZh" }
if (-not (Test-Path $manualEn)) { Fail "missing manual: $manualEn" }

$logo = Join-Path $here 'assets\logo.png'
if (-not (Test-Path $logo)) { Fail "missing logo: $logo" }

Write-Host 'staging installer payload...'
foreach ($path in @($payload, $stage)) {
    if (Test-Path $path) { Remove-Item $path -Recurse -Force }
}
New-Item -ItemType Directory -Force -Path $payload | Out-Null

foreach ($v in $variants) {
    $dir = Join-Path $payload "plug-ins\$v"
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    foreach ($e in $wasmEffects) {
        Copy-Item (Join-Path $e.Root "dist\$v\$($e.File)") (Join-Path $dir $e.File) -Force
    }
}

$helpersDir = Join-Path $payload 'helpers'
New-Item -ItemType Directory -Force -Path $helpersDir | Out-Null
foreach ($h in $helpers) {
    Copy-Item $h.Src (Join-Path $helpersDir $h.File) -Force
}

New-Item -ItemType Directory -Force -Path (Join-Path $payload 'scripts\ScriptUI Panels') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $payload 'models') | Out-Null
Copy-Item $script (Join-Path $payload 'scripts\mos-load-helpers.jsx') -Force
Copy-Item $looksJsx (Join-Path $payload 'scripts\ScriptUI Panels\mos_looks_editor.jsx') -Force
Copy-Item $depthWorker (Join-Path $payload 'models\mos_depth_worker.py') -Force
New-Item -ItemType Directory -Force -Path (Join-Path $payload 'manual\zh') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $payload 'manual\en') | Out-Null
Copy-Item $manualZh (Join-Path $payload 'manual\zh\安装说明.md') -Force
Copy-Item $manualEn (Join-Path $payload 'manual\en\Install-Guide.md') -Force

$zip = Join-Path $stage 'payload.zip'
New-Item -ItemType Directory -Force -Path $stage | Out-Null
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($payload, $zip, [System.IO.Compression.CompressionLevel]::Optimal, $false)
Write-Host ("payload {0:N0} bytes ({1} variants x {2} wasm + {3} helpers + worker + companion jsx)" -f (Get-Item $zip).Length, $variants.Count, $wasmEffects.Count, $helpers.Count)

$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path $csc)) {
    $csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319\csc.exe'
}
if (-not (Test-Path $csc)) { Fail 'csc.exe (.NET Framework 4) not found' }

New-Item -ItemType Directory -Force -Path $release | Out-Null
$exe = Join-Path $release "MOS-Suite-Setup-$version.exe"
$sources = Get-ChildItem (Join-Path $here 'src') -Filter *.cs | ForEach-Object { $_.FullName }

$cscArgs = @(
    '/nologo',
    '/target:winexe',
    '/platform:anycpu',
    '/optimize+',
    '/codepage:65001',
    "/win32manifest:$here\app.manifest",
    "/resource:$zip,Payload",
    "/resource:$logo,Logo"
)
$icon = Join-Path $here 'assets\logo.ico'
if (Test-Path $icon) { $cscArgs += "/win32icon:$icon" }
$cscArgs += @(
    '/r:System.dll',
    '/r:System.Drawing.dll',
    '/r:System.Windows.Forms.dll',
    '/r:System.IO.Compression.dll',
    '/r:System.IO.Compression.FileSystem.dll',
    "/out:$exe"
)
$cscArgs += $sources

Write-Host "compiling $exe ..."
& $csc @cscArgs
if ($LASTEXITCODE -ne 0) { Fail "csc failed with exit code $LASTEXITCODE" }
if (-not (Test-Path $exe)) { Fail 'installer was not produced' }

$info = Get-Item $exe
Write-Host ("built {0} ({1:N0} bytes)" -f $info.Name, $info.Length) -ForegroundColor Green

# ---------------- Unified Release ZIP ----------------

Write-Host 'packaging unified Windows release archive...'
$bundleStage = Join-Path $stage "MOS-Suite-$version"
$bundleManual = Join-Path $bundleStage 'manual'
New-Item -ItemType Directory -Force -Path (Join-Path $bundleManual 'plug-ins') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $bundleManual 'helpers') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $bundleManual 'Scripts\Startup') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $bundleManual 'Scripts\ScriptUI Panels') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $bundleManual 'models') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $bundleStage 'docs\zh') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $bundleStage 'docs\en') | Out-Null

Copy-Item $exe (Join-Path $bundleStage "MOS-Suite-Setup-$version.exe") -Force
foreach ($v in $variants) {
    $vDir = Join-Path $bundleManual "plug-ins\$v"
    New-Item -ItemType Directory -Force -Path $vDir | Out-Null
    foreach ($e in $wasmEffects) {
        Copy-Item (Join-Path $e.Root "dist\$v\$($e.File)") (Join-Path $vDir $e.File) -Force
    }
}
foreach ($h in $helpers) {
    Copy-Item $h.Src (Join-Path $bundleManual "helpers\$($h.File)") -Force
}
Copy-Item $script (Join-Path $bundleManual 'Scripts\Startup\mos-load-helpers.jsx') -Force
Copy-Item $looksJsx (Join-Path $bundleManual 'Scripts\ScriptUI Panels\mos_looks_editor.jsx') -Force
Copy-Item $depthWorker (Join-Path $bundleManual 'models\mos_depth_worker.py') -Force
Copy-Item $manifestPath (Join-Path $bundleStage 'manifest.json') -Force

$cfgZh = @"
{
  "schema": 2,
  "suiteVersion": "$version",
  "namesLanguage": "system",
  "paramsLanguage": "zh",
  "namesResolved": "zh",
  "paramsResolved": "zh",
  "effectsLanguage": "zh"
}
"@
$cfgEn = @"
{
  "schema": 2,
  "suiteVersion": "$version",
  "namesLanguage": "en",
  "paramsLanguage": "en",
  "namesResolved": "en",
  "paramsResolved": "en",
  "effectsLanguage": "en"
}
"@
[System.IO.File]::WriteAllText((Join-Path $bundleManual 'mos-suite.zh.json'), $cfgZh, (New-Object System.Text.UTF8Encoding($false)))
[System.IO.File]::WriteAllText((Join-Path $bundleManual 'mos-suite.en.json'), $cfgEn, (New-Object System.Text.UTF8Encoding($false)))

Copy-Item $manualZh (Join-Path $bundleStage 'docs\zh\安装说明.md') -Force
Copy-Item $manualEn (Join-Path $bundleStage 'docs\en\Install-Guide.md') -Force
$license = Join-Path $suite 'LICENSE'
if (Test-Path $license) { Copy-Item $license (Join-Path $bundleStage 'LICENSE') -Force }

$topReadme = @"
# MOS Suite v$version for EffectCraft (Windows)

- 39 open-source effects (34 external helpers + 5 WASM) across 8 groups.
- ``MOS 效果`` and ``MOS 液态`` removed; ``mos_镜头光晕`` merged into ``mos_光工厂`` (v1.1.0).
- Optional online download for Depth Anything V2 Small (~94.5 MB, SHA-256 verified) inside the installer, or download manually — see ``docs\zh\安装说明.md`` / ``docs\en\Install-Guide.md``.
"@
[System.IO.File]::WriteAllText((Join-Path $bundleStage 'README_请先阅读.md'), $topReadme, (New-Object System.Text.UTF8Encoding($false)))

$releaseZip = Join-Path $release "MOS-Suite-$version-windows.zip"
if (Test-Path $releaseZip) { Remove-Item $releaseZip -Force }
[System.IO.Compression.ZipFile]::CreateFromDirectory($bundleStage, $releaseZip, [System.IO.Compression.CompressionLevel]::Optimal, $true)
$zipInfo = Get-Item $releaseZip
Write-Host ("packaged {0} ({1:N0} bytes)" -f $zipInfo.Name, $zipInfo.Length) -ForegroundColor Green

# ---------------- Standalone Manual-Only ZIP ----------------

$manualStage = Join-Path $stage "MOS-Suite-Manual-$version-windows"
New-Item -ItemType Directory -Force -Path $manualStage | Out-Null
Copy-Item $bundleManual (Join-Path $manualStage 'manual') -Recurse -Force
Copy-Item (Join-Path $bundleStage 'docs') (Join-Path $manualStage 'docs') -Recurse -Force
Copy-Item $manifestPath (Join-Path $manualStage 'manifest.json') -Force
if (Test-Path $license) { Copy-Item $license (Join-Path $manualStage 'LICENSE') -Force }
[System.IO.File]::WriteAllText((Join-Path $manualStage 'README_请先阅读.md'), $topReadme, (New-Object System.Text.UTF8Encoding($false)))

$manualZip = Join-Path $release "MOS-Suite-Manual-$version-windows.zip"
if (Test-Path $manualZip) { Remove-Item $manualZip -Force }
[System.IO.Compression.ZipFile]::CreateFromDirectory($manualStage, $manualZip, [System.IO.Compression.CompressionLevel]::Optimal, $true)
$manualZipInfo = Get-Item $manualZip
Write-Host ("packaged {0} ({1:N0} bytes)" -f $manualZipInfo.Name, $manualZipInfo.Length) -ForegroundColor Green
