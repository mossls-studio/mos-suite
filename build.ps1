# build.ps1 — build all 39 effects (5 WASM + 34 helpers), the M3 installer, and release ZIPs.
param(
    [switch]$SkipWasm,
    [switch]$SkipHelper
)

$ErrorActionPreference = 'Stop'
$suite = $PSScriptRoot
$mos = Split-Path -Parent $suite
$manifestPath = Join-Path $suite 'manifest.json'

function Require($path, $what) {
    if (-not (Test-Path $path)) { throw "$what not found: $path" }
}

Require $manifestPath 'manifest.json'
$manifest = Get-Content $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json

if (-not $SkipWasm) {
    foreach ($e in $manifest.effects) {
        if ($e.type -ne 'wasm') { continue }
        $root = Join-Path $mos ($e.repo -replace '/', '\')
        Require (Join-Path $root 'build.js') "$($e.id) build.js"
        Write-Host "building $($e.id) ($($e.wasm))..."
        Push-Location $root; try { & node build.js; if ($LASTEXITCODE -ne 0) { throw "$($e.id) build failed" } } finally { Pop-Location }
    }
}

if (-not $SkipHelper) {
    $cargo = Get-Command cargo -ErrorAction SilentlyContinue
    if (-not $cargo -and (Test-Path 'D:\ruanjian\rust-env\activate.ps1')) {
        . 'D:\ruanjian\rust-env\activate.ps1'
        $cargo = Get-Command cargo -ErrorAction SilentlyContinue
    }
    if (-not $cargo) { throw 'cargo not found; install the Rust toolchain or pass -SkipHelper' }

    foreach ($e in $manifest.effects) {
        if ($e.type -ne 'helper') { continue }
        $root = Join-Path $mos ($e.repo -replace '/', '\')
        $exe = "$($e.bin).exe"
        $cargoToml = Join-Path $root 'helper\Cargo.toml'
        Require $cargoToml "$($e.id) Cargo.toml"
        Write-Host "building helper $($e.id)..."
        $targetDir = Join-Path $env:TEMP "mos-$($e.id)-target"
        & cargo build --release --manifest-path $cargoToml --target-dir $targetDir
        if ($LASTEXITCODE -ne 0) { throw "$($e.id) helper build failed" }
        $built = Join-Path $targetDir "release\$exe"
        Require $built "built $($e.id) helper"
        $distDir = Join-Path $root 'dist'
        New-Item -ItemType Directory -Force -Path $distDir | Out-Null
        Copy-Item $built (Join-Path $distDir $exe) -Force
        Write-Host "helper -> $(Join-Path $distDir $exe)"
    }
}

Write-Host 'building the installer & unified release archive...'
& (Join-Path $suite 'installer\build.ps1')
if ($LASTEXITCODE -ne 0) { throw 'installer build failed' }

Write-Host ''
Get-ChildItem (Join-Path $suite 'release') | Where-Object { $_.Extension -in @('.exe', '.zip') } | ForEach-Object {
    Write-Host ("release: {0} ({1:N0} bytes)" -f $_.FullName, $_.Length)
}
