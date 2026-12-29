# Run from PowerShell. Rebuild only when explicitly selected; keep manual edits by default.
param([switch]$Rebuild)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$blender = Join-Path $PSScriptRoot 'blender.cmd'
$asset = 'assets/characters/kestrel_07_bust.blend'
$frames = 'renders/raw/kestrel_orbit'
$out = 'deliverables/kestrel_07_orbit.mp4'
Push-Location $root
try {
    $null = Get-Command ffmpeg, ffprobe -ErrorAction Stop
    if ($Rebuild) {
        & $blender -b --factory-startup --python-exit-code 1 -P scripts/build_kestrel.py
        if ($LASTEXITCODE) { throw 'Kestrel build failed.' }
    }
    if (!(Test-Path $asset)) { throw 'Missing bust. Run with -Rebuild to generate the asset.' }
    & $blender -b --factory-startup $asset --python-exit-code 1 -P scripts/render_shot.py -- `
        --animation --engine cycles --res-pct 75 --samples 16 --start 1 --end 192 --out "$frames/kestrel_"
    if ($LASTEXITCODE) { throw 'Orbit render failed.' }
    foreach ($i in 1..192) {
        $frame = Join-Path $frames ('kestrel_{0:d4}.png' -f $i)
        if (!(Test-Path $frame)) { throw "Missing frame: $frame" }
    }
    & ffmpeg -y -v error -framerate 24 -start_number 1 -i "$frames/kestrel_%04d.png" `
        -frames:v 192 -an -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -movflags +faststart $out
    if ($LASTEXITCODE) { throw 'Orbit encode failed.' }
    $probe = & ffprobe -v error -select_streams v:0 -count_frames -of json `
        -show_entries stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration $out
    if ($LASTEXITCODE) { throw 'Orbit verification failed.' }
    $video = ($probe -join "`n" | ConvertFrom-Json).streams[0]
    if ($video.nb_read_frames -ne '192' -or $video.avg_frame_rate -ne '24/1' -or `
        $video.width -ne 1440 -or $video.height -ne 810 -or $video.codec_name -ne 'h264') {
        throw "Unexpected orbit format: $video"
    }
    Write-Output $video
    # FFmpeg counts frames from zero. Extract Blender frames 27, 69, 110 and 150.
    & ffmpeg -y -v error -xerror -i $out `
        -vf "select='eq(n,26)+eq(n,68)+eq(n,109)+eq(n,149)',crop=810:810:315:0,scale=480:480,tile=4x1:padding=2:color=0x192333" `
        -frames:v 1 deliverables/kestrel_07_views.png
    if ($LASTEXITCODE) { throw 'Orbit contact sheet failed.' }
    & $blender -b --factory-startup $asset --python-exit-code 1 -P scripts/render_shot.py -- `
        --frame 1 --camera K07_portrait --engine cycles --out deliverables/kestrel_07_portrait.png
    if ($LASTEXITCODE) { throw 'Portrait render failed.' }
} finally {
    Pop-Location
}
