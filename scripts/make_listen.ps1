# Re-render the independent five-second acting shot or reuse an existing PNG pass.
[CmdletBinding(DefaultParameterSetName='Render')]
param(
    [Parameter(ParameterSetName='Render')][switch]$Rebuild,
    [Parameter(ParameterSetName='Encode')][switch]$EncodeOnly
)
$ErrorActionPreference = 'Stop'
$blender = Join-Path $PSScriptRoot 'blender.cmd'
$scene = 'scenes/shots/sh030_listen.blend'
$frames = 'renders/raw/sh030_listen'
$movie = 'deliverables/sh030_listen_5s.mp4'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $null = Get-Command ffmpeg, ffprobe -ErrorAction Stop
    if ($Rebuild) {
        & $blender -b --factory-startup scenes/shots/sh030_signal_v3.blend `
            --python-exit-code 1 -P scripts/build_listen.py
        if ($LASTEXITCODE) { throw 'Acting scene build failed.' }
    }
    if (!(Test-Path $scene)) { throw 'Missing scene. Run with -Rebuild first.' }
    & $blender -b --factory-startup $scene --python-exit-code 1 -P scripts/verify_listen.py -- --mixdown
    if ($LASTEXITCODE) { throw 'Contact, timing or audio check failed.' }
    if (!$EncodeOnly) {
        & $blender -b --factory-startup $scene --python-exit-code 1 -P scripts/render_shot.py -- `
            --animation --engine cycles --res-pct 100 --samples 24 --start 1 --end 120 --out "$frames/act_"
        if ($LASTEXITCODE) { throw 'Acting render failed.' }
    }
    foreach ($n in 1..120) {
        $png = Join-Path $frames ('act_{0:d4}.png' -f $n)
        if (!(Test-Path $png -PathType Leaf)) { throw "Missing frame: $png" }
    }
    # Trim the last (partially filled) audio buffer to exactly 240,000 samples.
    & ffmpeg -y -v error -xerror -framerate 24 -start_number 1 -i "$frames/act_%04d.png" `
        -i renders/comp/sh030_listen_fx.wav -map 0:v:0 -map 1:a:0 -t 5 `
        -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' -colorspace bt709 `
        -color_trc bt709 -color_primaries bt709 -c:v libx264 -preset slow -crf 15 `
        -af 'atrim=end_sample=240000' -c:a aac -ar 48000 -b:a 256k -movflags +faststart $movie
    if ($LASTEXITCODE) { throw 'H.264 / AAC encode failed.' }
    $probe = & ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,avg_frame_rate,nb_read_frames,duration,sample_rate,channels `
        -count_frames -of json $movie
    if ($LASTEXITCODE) { throw 'Cannot probe acting output.' }
    $streams = ($probe -join "`n" | ConvertFrom-Json).streams
    $v = $streams | Where-Object codec_type -eq 'video'
    $a = $streams | Where-Object codec_type -eq 'audio'
    if ($v.width -ne 1920 -or $v.height -ne 1080 -or $v.nb_read_frames -ne '120' -or `
        $v.codec_name -ne 'h264' -or $v.avg_frame_rate -ne '24/1' -or $v.duration -ne '5.000000' -or `
        $a.codec_name -ne 'aac' -or $a.channels -ne 2 -or $a.sample_rate -ne '48000' -or $a.duration -ne '5.000000') {
        throw "Unexpected stream format: $probe"
    }
    Write-Output $probe
    & ffmpeg -y -v error -xerror -i $movie `
        -vf "select='eq(n,11)+eq(n,44)+eq(n,71)+eq(n,105)',scale=960:540:flags=lanczos,tile=2x2:padding=2:color=0x141d2a" `
        -frames:v 1 deliverables/sh030_listen_beats.png
    if ($LASTEXITCODE) { throw 'Review sheet failed.' }
    Copy-Item "$frames/act_0106.png" -Destination deliverables/sh030_listen.png
} finally {
    Pop-Location
}
