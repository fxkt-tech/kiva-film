param(
    [int]$ResPct = 25,
    [int]$Samples = 8,
    [switch]$SkipBuild,
    [switch]$SkipRender
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not $SkipBuild) {
    Write-Host "[kiva] Building previz scene..."
    & "$PSScriptRoot\blender.cmd" -b --factory-startup --python scripts/build_previz.py
    if ($LASTEXITCODE -ne 0) { throw "build_previz failed ($LASTEXITCODE)" }
}

$framesDir = "renders\raw\previz_30s\frames"
if (-not $SkipRender) {
    New-Item -ItemType Directory -Force -Path $framesDir | Out-Null
    Get-ChildItem $framesDir -Filter "previz_*.png" -ErrorAction SilentlyContinue | Remove-Item -Force
    Write-Host "[kiva] Rendering 720 EEVEE previz frames (res ${ResPct}%, ${Samples} TAA)..."
    & "$PSScriptRoot\blender.cmd" -b scenes/shots/previz_30s.blend --python scripts/render_shot.py -- --animation --start 1 --end 720 --engine eevee --samples $Samples --res-pct $ResPct --out renders/raw/previz_30s/frames/previz_
    if ($LASTEXITCODE -ne 0) { throw "previz render failed ($LASTEXITCODE)" }
}

New-Item -ItemType Directory -Force -Path "renders\preview", "deliverables" | Out-Null
Write-Host "[kiva] Encoding MP4..."
ffmpeg -y -hide_banner -loglevel error -framerate 24 -start_number 1 -i renders/raw/previz_30s/frames/previz_%04d.png -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart renders/preview/previz_30s_480p.mp4
if ($LASTEXITCODE -ne 0) { throw "ffmpeg failed ($LASTEXITCODE)" }

Copy-Item "renders/preview/previz_30s_480p.mp4" "deliverables/previz_30s_480p.mp4" -Force
Write-Host "[kiva] Previz ready: deliverables/previz_30s_480p.mp4"
