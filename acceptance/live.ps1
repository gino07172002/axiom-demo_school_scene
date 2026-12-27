# Plays the real window through its control port: title, tour, walking and the prompts. Pictures go
# to acceptance/out/live. Stops only the process it started. -Map does only the part with the map.
param([int]$Port = 4871, [switch]$Release, [switch]$Map)
$ErrorActionPreference = 'Stop'
# The game writes UTF-8; read as anything else, a name can swallow the quote after it.
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$root = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $root ("target\{0}\school.exe" -f $(if ($Release) { 'release' } else { 'debug' }))
$out = Join-Path $root 'acceptance\out\live'
New-Item -ItemType Directory -Force $out | Out-Null
# The world in a database of an earlier run may have another format.
Remove-Item "$out\live.sqlite*" -ErrorAction SilentlyContinue
$env:AXIOM_WINDOW_SIZE = '1280x720' # what a player starts with (school-app, WINDOW)
$env:AXIOM_PLAYER_NO_DIALOG = '1'
$game = Start-Process $exe "--db `"$out\live.sqlite`" --pack `"$root\content\campus`" play --start --no-fps --port $Port" `
    -PassThru -RedirectStandardOutput "$out\play.out" -RedirectStandardError "$out\play.err"
$null = $game.Handle
$observe = "$out\observe.json"
[IO.File]::WriteAllText($observe, '{"op":"observe"}')
function Send($request) {
    $file = "$out\request.json"
    [IO.File]::WriteAllText($file, ($request | ConvertTo-Json -Depth 8 -Compress))
    $answer = & $exe --connect "127.0.0.1:$Port" rpc $file
    if ($LASTEXITCODE) { throw "request failed: $answer" }
    $answer
}
function School($action, $arguments = @{}) {
    $null = Send @{ op = 'command'; command = @{ kind = 'call'; capability = 'school'; action = $action; args = $arguments } }
}
Add-Type -Namespace School -Name Window -MemberDefinition @'
[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr window, uint message, IntPtr w, IntPtr l);
[DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr window, out Rect r);
public struct Rect { public int Left, Top, Right, Bottom; }
'@
# A click and a key as messages to the game's window: the real mouse and keyboard stay the user's.
# The place is given in parts of the window.
function Click($x, $y) {
    $r = New-Object School.Window+Rect
    $null = [School.Window]::GetClientRect($game.MainWindowHandle, [ref]$r)
    $at = [IntPtr]((([int]($r.Bottom * $y)) -shl 16) -bor [int]($r.Right * $x))
    foreach ($m in @(0x200, 0), @(0x201, 1), @(0x202, 0)) {
        $null = [School.Window]::PostMessage($game.MainWindowHandle, $m[0], [IntPtr]$m[1], $at)
        Start-Sleep -Milliseconds 120
    }
}
function Key($code, $scan) {
    $null = [School.Window]::PostMessage($game.MainWindowHandle, 0x100, [IntPtr]$code, [IntPtr](1 -bor ($scan -shl 16)))
    Start-Sleep -Milliseconds 200
    $null = [School.Window]::PostMessage($game.MainWindowHandle, 0x101, [IntPtr]$code, [IntPtr](0xC0000001L -bor ($scan -shl 16)))
    Start-Sleep -Milliseconds 300
}
function Seen { (Send @{ op = 'observe' } | ConvertFrom-Json).observation.school }
# A slow frame may come between a click and what it does.
function Expect($what, $wanted) {
    foreach ($try in 1..20) {
        $is = (Seen).$what
        if ($is -eq $wanted) { return }
        Start-Sleep -Milliseconds 250
    }
    throw "$what is '$is', not '$wanted'"
}
function Bakes { (Send @{ op = 'observe' } | ConvertFrom-Json).observation.school.bakes }
# A real mouse can turn the view while the window has it, so the player is put in place right before
# each picture.
function View($name, $place) { School place $place; Start-Sleep -Milliseconds 250; Picture $name }
function Picture($name) {
    # The engine never overwrites a picture.
    Remove-Item "$out\$name.png" -ErrorAction SilentlyContinue
    $null = Send @{ op = 'screenshot'; path = "$out\$name.png" }
}
try {
    $ready = $false
    foreach ($try in 1..60) {
        Start-Sleep -Milliseconds 500
        if ($game.HasExited) { throw "the game ended: $(Get-Content "$out\play.err" -Raw)" }
        $probe = New-Object Net.Sockets.TcpClient
        try { $probe.Connect('127.0.0.1', $Port); $ready = $true; break } catch { } finally { $probe.Dispose() }
    }
    if (-not $ready) { throw 'the game did not answer in 30 s' }
    # Until the campus is loaded it says so instead of answering.
    foreach ($try in 1..120) {
        $seen = & { $ErrorActionPreference = 'Continue'; & $exe --connect "127.0.0.1:$Port" rpc $observe 2>$null }
        if ("$seen" -match '"ready":\s*true') { break }
        Start-Sleep -Milliseconds 250
    }
    if ("$seen" -notmatch '"ready":\s*true') { throw "the campus was not loaded in 30 s: $seen" }
    Picture 'title'
    # The map: M opens it on the storey one is on.
    School mode @{ mode = 'walk' }
    School place @{ at = @(10, 3.6, -8.8); yaw = 90; pitch = 0 }; Start-Sleep 1
    Key 0x4D 0x32; Expect 'sheet' '本館 2階'; Picture 'map-level'
    foreach ($sheet in @('campus'), @('gym', '体育館', 0), @('clubs', '部室棟', 1), @('office', '管理棟', 0)) {
        if ($sheet[1]) { School map @{ building = $sheet[1]; level = $sheet[2] } } else { School map }
        Start-Sleep -Milliseconds 300; Picture "map-$($sheet[0])"
    }
    # By mouse: the whole campus, the gymnasium, its stage, and there through black.
    Click 0.745 0.083; Expect 'sheet' '県立青葉台高等学校'
    Click 0.59 0.295; Expect 'sheet' '体育館'
    Click 0.517 0.245
    foreach ($n in 1..3) { Picture "fade-$n" }
    Expect 'mode' 'walk'; Expect 'area' 'C/stage'; Expect 'dark' 0; Picture 'map-arrived'
    Key 0x4D 0x32; Expect 'sheet' '体育館'
    Key 0x4D 0x32; Expect 'mode' 'walk'
    Key 0x08 0x0E; Expect 'mode' 'title'; Expect 'dark' 0
    Click 0.2 0.33; Expect 'mode' 'walk'; Expect 'dark' 0
    if ($Map) { 'the map works'; return }
    School mode @{ mode = 'tour' }; School tour @{ step = 1 }; Start-Sleep 2; Picture 'tour'
    School mode @{ mode = 'walk' }
    $door = @{ at = @(5.4, 0, -8.9); yaw = 180; pitch = -8 }
    $switch = @{ at = @(6.84, 0, -6.4); yaw = 0; pitch = -23 }
    School place $door; Start-Sleep 1; View 'prompt-door' $door
    School use @{ id = 'A-1F/1-1/door-front' }; Start-Sleep 2; View 'door-open' $door
    View 'aisle' @{ at = @(9.6, 0, -3.65); yaw = 285; pitch = -18 }
    View 'door-frame' @{ at = @(8.6, 0, -8.7); yaw = 240; pitch = -8 }
    View 'prompt-switch-day' $switch
    School time @{ id = 'night'; seconds = 1 }; Start-Sleep 3; View 'prompt-switch-night' $switch
    School use @{ id = 'A-1F/1-1/switch' }; Start-Sleep 1; View 'prompt-dark-room' $switch
    View 'dark-room' @{ at = @(12.4, 0, -6.4); yaw = 236; pitch = -4 }
    # Probes are baked for rooms that come near, not all the time.
    Start-Sleep 12
    $still = Bakes
    Start-Sleep 3
    if ((Bakes) -ne $still) { throw 'probes are baked again although nothing changes' }
    foreach ($x in (14..44) + (44..14)) { School place @{ at = @($x, 0, -8.8); yaw = 90; pitch = 0 }; Start-Sleep -Milliseconds 60 }
    Start-Sleep 1
    "$((Bakes) - $still) probes baked on 60 m of corridor, $still before"
    Send @{ op = 'observe' } | Set-Content "$out\observe.json"
    $bad = Select-String -Path "$out\play.err" -Pattern 'disabled|panicked' | Select-Object -First 1
    if ($bad) { throw "the game reported: $($bad.Line)" }
    'live run finished'
} finally {
    Remove-Item Env:AXIOM_WINDOW_SIZE
    if (-not $game.HasExited) { $game.Kill(); $game.WaitForExit() }
}
