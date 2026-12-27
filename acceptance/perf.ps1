# Frame time of the real window without vsync, with the GPU's clock beside every number: a sample
# during which it fell below 1400 MHz does not count (docs/ACCEPTANCE.md, C-1). `mcycles` is the
# GPU's work for a frame, millions of clock cycles, and compares runs at different clocks as long as
# the GPU is what limits them (`busy` near 100). About a minute. The window must stay in
# front. Writes acceptance/out/perf/perf.json. A laptop throttles after a few seconds of load:
# -CoolTo 60 waits (at most 40 s) for a cool GPU; then measure one view at a time. -Exe and -Pack
# measure another build, for a comparison.
param([int]$Port = 4872, [switch]$Release, [double]$Seconds = 2, [int]$CoolTo = 0,
    [string[]]$Times = @('morning', 'night'), [string[]]$Levels = @('high', 'low'), [string[]]$Only = @(),
    [string]$Exe = '', [string]$Pack = '')
$ErrorActionPreference = 'Stop'
# The game answers in UTF-8, whatever the console it is measured from is set to.
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$root = Split-Path $PSScriptRoot -Parent
if (-not $Exe) { $Exe = Join-Path $root ("target\{0}\school.exe" -f $(if ($Release) { 'release' } else { 'debug' })) }
if (-not $Pack) { $Pack = "$root\content\campus" }
$out = Join-Path $root 'acceptance\out\perf'
New-Item -ItemType Directory -Force $out | Out-Null
# The world in a database of an earlier run may have another format.
Remove-Item "$out\perf.sqlite*" -ErrorAction SilentlyContinue
$env:AXIOM_PLAYER_NO_DIALOG = '1'
function Heat { [int](nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits) }
if ($CoolTo) { foreach ($try in 1..20) { if ((Heat) -le $CoolTo) { break }; Start-Sleep 2 } }
$log = "$out\gpu.csv"
function GpuLog {
    $stream = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
    try { $text = (New-Object IO.StreamReader $stream).ReadToEnd() } finally { $stream.Dispose() }
    # The last line may be half written.
    @($text -split "`r?`n" | Where-Object { $_ -match '^\d+, \d+, \d+, \d+$' } | ForEach-Object { , [int[]]($_ -split ', ') })
}
$game = Start-Process $exe "--db `"$out\perf.sqlite`" --pack `"$Pack`" play --start --no-fps --port $Port" `
    -PassThru -RedirectStandardOutput "$out\play.out" -RedirectStandardError "$out\play.err"
$null = $game.Handle
function Send($request) {
    [IO.File]::WriteAllText("$out\request.json", ($request | ConvertTo-Json -Depth 8 -Compress))
    # What the client writes to its error stream must not end the script.
    $ErrorActionPreference = "Continue"
    $answer = & $exe --connect "127.0.0.1:$Port" rpc "$out\request.json" 2>$null
    if ($LASTEXITCODE) { throw "request failed: $answer" }
    $answer | ConvertFrom-Json
}
function School($action, $arguments) {
    $null = Send @{ op = 'command'; command = @{ kind = 'call'; capability = 'school'; action = $action; args = $arguments } }
}
function Look { (Send @{ op = 'observe' }).observation }
# The number of frames at the moment the engine renews it, which it does only now and then. By the
# wall clock: the game's own time stands still for whatever a frame takes beyond 100 ms.
function Mark {
    $old = (Look).frame.frames
    foreach ($try in 1..40) {
        $seen = Look
        if ($seen.frame.frames -ne $old) { break }
        Start-Sleep -Milliseconds 30
    }
    [pscustomobject]@{ at = $watch.Elapsed.TotalSeconds; frames = $seen.frame.frames; seen = $seen }
}
$watch = [Diagnostics.Stopwatch]::StartNew()
$views = @(
    @{ name = 'classroom'; pose = @{ at = @(12.7, 0, -6.7); yaw = 243; pitch = -4 } },
    @{ name = 'corridor'; pose = @{ at = @(44, 0, -8.9); yaw = 270; pitch = 0 } },
    @{ name = 'toilet'; pose = @{ at = @(29.2, 0, -5.4); yaw = 176; pitch = -4 } },
    @{ name = 'front'; pose = @{ at = @(60, 0, 32); yaw = 315; pitch = 6 } },
    @{ name = 'roof'; pose = @{ at = @(8, 10.86, -8.9); yaw = 90; pitch = 0 } },
    @{ name = 'arena'; pose = @{ at = @(78.2, 0, -16.4); yaw = 32; pitch = 4 } },
    @{ name = 'stage'; pose = @{ at = @(85, 1, -50.6); yaw = 170; pitch = -2 } },
    @{ name = 'pool'; pose = @{ at = @(76.3, 1.3, 1.8); yaw = 122; pitch = -6 } },
    @{ name = 'avenue'; pose = @{ at = @(-59.6, -0.16, -20.4); yaw = 88; pitch = 4 } }
)
$meter = $null
try {
    $meter = Start-Process nvidia-smi '--query-gpu=clocks.gr,temperature.gpu,utilization.gpu,memory.used --format=csv,noheader,nounits -lms 200' `
        -PassThru -WindowStyle Hidden -RedirectStandardOutput $log
    $ready = $false
    foreach ($try in 1..60) {
        Start-Sleep -Milliseconds 500
        if ($game.HasExited) { throw "the game ended: $(Get-Content "$out\play.err" -Raw)" }
        $probe = New-Object Net.Sockets.TcpClient
        try { $probe.Connect('127.0.0.1', $Port); $ready = $true; break } catch { } finally { $probe.Dispose() }
    }
    if (-not $ready) { throw 'the game did not answer in 30 s' }
    # Until the campus is loaded it says so instead of answering.
    [IO.File]::WriteAllText("$out\observe.json", '{"op":"observe"}')
    foreach ($try in 1..120) {
        $seen = & { $ErrorActionPreference = 'Continue'; & $exe --connect "127.0.0.1:$Port" rpc "$out\observe.json" 2>$null }
        if ("$seen" -match '"ready":\s*true') { break }
        Start-Sleep -Milliseconds 250
    }
    $null = Send @{ op = 'command'; command = @{ kind = 'setting'; key = 'display.vsync'; value = $false } }
    School mode @{ mode = 'walk' }
    $rows = foreach ($time in $Times) {
        School time @{ id = $time; seconds = 0 }
        # The probes are baked again for the new light, a few faces a frame.
        foreach ($try in 1..30) { Start-Sleep -Milliseconds 500; if ((Look).ibl.pending_bakes -eq 0 -and $try -gt 3) { break } }
        foreach ($level in $Levels) {
            School quality @{ level = $level }
            foreach ($view in $views | Where-Object { -not $Only -or $_.name -in $Only }) {
                School place $view.pose
                Start-Sleep -Milliseconds 700
                $from = (GpuLog).Count
                $a = Mark
                do { Start-Sleep -Milliseconds 200; $b = Mark } until (
                    $b.at - $a.at -ge 5 * $Seconds -or ($b.at - $a.at -ge $Seconds -and $b.frames - $a.frames -ge 10))
                $span = $b.at - $a.at
                $count = $b.frames - $a.frames
                $gpu = @(GpuLog | Select-Object -Skip $from)
                $sampled = $count -ge 10 -and $gpu.Count -ge 5
                $clock = $gpu | ForEach-Object { $_[0] } | Measure-Object -Average -Minimum
                $ms = if ($sampled) { 1000 * $span / $count }
                [pscustomobject]@{
                    time = $time; quality = $level; view = $view.name
                    ms = $(if ($sampled) { [math]::Round($ms, 1) })
                    mcycles = $(if ($sampled) { [math]::Round($ms * $clock.Average / 1000, 1) })
                    ssao = $(if ($b.seen.render_post.ssao) { $b.seen.render_post.gpu_ms.ssao }); lights = $b.seen.lighting.local_lights
                    mhz = [int]$clock.Average; mhz_min = $clock.Minimum
                    busy = [int]($gpu | ForEach-Object { $_[2] } | Measure-Object -Average).Average
                    celsius = ($gpu | ForEach-Object { $_[1] } | Measure-Object -Maximum).Maximum
                    vram_mb = ($gpu | ForEach-Object { $_[3] } | Measure-Object -Maximum).Maximum
                    calls = $b.seen.draw.calls; shadow_calls = $b.seen.draw.shadow_calls; triangles = $b.seen.draw.triangles
                    textures_mb = [math]::Round($b.seen.mesh_textures.bytes / 1MB, 1); valid = $sampled -and $clock.Minimum -ge 1400; present = $b.seen.display.present_mode; bakes = $b.seen.ibl.pending_bakes
                }
            }
        }
    }
    ConvertTo-Json @($rows) | Set-Content "$out\perf.json" -Encoding utf8
    $rows | Format-Table -AutoSize | Out-String -Width 240
} finally {
    if ($meter -and -not $meter.HasExited) { $meter.Kill() }
    if (-not $game.HasExited) { $game.Kill(); $game.WaitForExit() }
}
