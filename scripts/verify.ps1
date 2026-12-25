# Walks through the school without a window: the scenarios of acceptance/scenarios.mjs, a few at the
# same time (more of them run out of memory). Their reports go to acceptance/out/scenario.
param([switch]$Release, [int]$AtOnce = 4)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $root ("target\{0}\school.exe" -f $(if ($Release) { 'release' } else { 'debug' }))
$out = Join-Path $root 'acceptance\out\scenario'
New-Item -ItemType Directory -Force $out | Out-Null
node "$root\acceptance\scenarios.mjs" | Out-Null
if ($LASTEXITCODE) { throw 'scenarios.mjs failed' }
$running = @()
$runs = Get-ChildItem "$root\acceptance\scenario\*.json" | ForEach-Object {
    while (@($running | Where-Object { -not $_.HasExited }).Count -ge $AtOnce) { Start-Sleep -Milliseconds 200 }
    $name = $_.BaseName
    $arguments = '--db :memory: --seed-pack "{0}\content\campus" scenario "{1}"' -f $root, $_.FullName
    $process = Start-Process $exe $arguments -NoNewWindow -PassThru `
        -RedirectStandardOutput "$out\$name.out" -RedirectStandardError "$out\$name.err"
    $null = $process.Handle # keeps the exit code readable
    $running += $process
    [pscustomobject]@{ Name = $name; Process = $process }
}
$failed = 0
foreach ($run in $runs) {
    if (-not $run.Process.WaitForExit(120000)) { $run.Process.Kill(); $run.Process.WaitForExit() }
    if ($run.Process.ExitCode -eq 0) { "PASS $($run.Name)" }
    else { $failed++; "FAIL $($run.Name)"; Get-Content "$out\$($run.Name).err" -TotalCount 5 }
}
exit $failed
