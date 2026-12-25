# Frame time of the real window without vsync, with the GPU's clock beside every number: a sample
# below 1400 MHz does not count (docs/ACCEPTANCE.md, C-1). About a minute. The window must stay in
# front. Writes acceptance/out/perf/perf.json. A laptop throttles after a few seconds of load:
# -CoolTo 60 waits (at most three minutes) for a cool GPU; then measure one view at a time.
param([int]$Port = 4872, [switch]$Release, [double]$Seconds = 3, [int]$CoolTo = 0,
    [string[]]$Times = @('morning', 'night'), [string[]]$Levels = @('high', 'low'), [string[]]$Only = @())
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $root ("target\{0}\school.exe" -f $(if ($Release) { 'release' } else { 'debug' }))
$out = Join-Path $root 'acceptance\out\perf'
New-Item -ItemType Directory -Force $out | Out-Null
# The world in a database of an earlier run may have another format.
Remove-Item "$out\perf.sqlite*" -ErrorAction SilentlyContinue
$env:AXIOM_PLAYER_NO_DIALOG = '1'
function Gpu { (nvidia-smi --query-gpu=clocks.gr,temperature.gpu,clocks_throttle_reasons.active,memory.used --format=csv,noheader,nounits) -split ',\s*' }
if ($CoolTo) { foreach ($try in 1..60) { if ([int](Gpu)[1] -le $CoolTo) { break }; Start-Sleep 3 } }
$game = Start-Process $exe "--db `"$out\perf.sqlite`" --pack `"$root\content\campus`" play --start --port $Port" `
    -PassThru -RedirectStandardOutput "$out\play.out" -RedirectStandardError "$out\play.err"
$null = $game.Handle
function Send($request) {
    [IO.File]::WriteAllText("$out\request.json", ($request | ConvertTo-Json -Depth 8 -Compress))
    $answer = & $exe --connect "127.0.0.1:$Port" rpc "$out\request.json"
    if ($LASTEXITCODE) { throw "request failed: $answer" }
    $answer | ConvertFrom-Json
}
function School($action, $arguments) {
    $null = Send @{ op = 'command'; command = @{ kind = 'call'; capability = 'school'; action = $action; args = $arguments } }
}
function Look { (Send @{ op = 'observe' }).observation }
$views = @(
    @{ name = 'classroom'; pose = @{ at = @(12.7, 0, -6.7); yaw = 243; pitch = -4 } },
    @{ name = 'corridor'; pose = @{ at = @(21.2, 0, -8.9); yaw = 270; pitch = 0 } },
    @{ name = 'yard'; pose = @{ at = @(-5, 0, -25); yaw = 135; pitch = 2 } }
)
try {
    $ready = $false
    foreach ($try in 1..60) {
        Start-Sleep -Milliseconds 500
        if ($game.HasExited) { throw "the game ended: $(Get-Content "$out\play.err" -Raw)" }
        $probe = New-Object Net.Sockets.TcpClient
        try { $probe.Connect('127.0.0.1', $Port); $ready = $true; break } catch { } finally { $probe.Dispose() }
    }
    if (-not $ready) { throw 'the game did not answer in 30 s' }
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
                $a = Look
                Start-Sleep -Milliseconds ([int]($Seconds * 500))
                $gpu = Gpu
                # The engine renews what `observe` says only now and then.
                foreach ($try in 1..16) {
                    Start-Sleep -Milliseconds ([int]($Seconds * 125))
                    $b = Look
                    if ($b.elapsed_seconds - $a.elapsed_seconds -ge $Seconds) { break }
                }
                $span = $b.elapsed_seconds - $a.elapsed_seconds
                $count = $b.frame.frames - $a.frame.frames
                $sampled = $span -ge 1 -and $count -ge 10
                [pscustomobject]@{
                    time = $time; quality = $level; view = $view.name
                    ms = $(if ($sampled) { [math]::Round(1000 * $span / $count, 1) })
                    ssao = $(if ($b.render_post.ssao) { $b.render_post.gpu_ms.ssao }); lights = $b.lighting.local_lights
                    mhz = [int]$gpu[0]; celsius = [int]$gpu[1]; throttle = $gpu[2]; vram_mb = [int]$gpu[3]
                    valid = $sampled -and [int]$gpu[0] -ge 1400; present = $b.display.present_mode; bakes = $b.ibl.pending_bakes
                }
            }
        }
    }
    ConvertTo-Json @($rows) | Set-Content "$out\perf.json" -Encoding utf8
    $rows | Format-Table -AutoSize | Out-String -Width 200
} finally {
    if (-not $game.HasExited) { $game.Kill(); $game.WaitForExit() }
}
