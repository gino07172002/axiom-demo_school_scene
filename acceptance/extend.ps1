# Changes copies of the school's descriptions and looks whether they build, can be walked through,
# or are refused (docs/ACCEPTANCE.md, A1). The changed schools stay in acceptance/out/extend.
param([string[]]$Only = @(), [int]$AtOnce = 3)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$out = "$root\acceptance\out\extend"
$exe = "$root\target\debug\school.exe"
$console = [Console]::OutputEncoding
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$failed = 0
# Starts a program for every case, a few at the same time, and waits for all of them.
function Start-Jobs($cases, $name, $program, $arguments) {
    $jobs = @()
    foreach ($case in $cases) {
        while (@($jobs | Where-Object { -not $_.Process.HasExited }).Count -ge $AtOnce) { Start-Sleep -Milliseconds 200 }
        $process = Start-Process $program (& $arguments $case.FullName) -NoNewWindow -PassThru `
            -RedirectStandardOutput "$($case.FullName)\$name.out" -RedirectStandardError "$($case.FullName)\$name.err"
        $null = $process.Handle # keeps the exit code readable
        $jobs += [pscustomobject]@{ Case = $case; Process = $process }
    }
    foreach ($job in $jobs) {
        if (-not $job.Process.WaitForExit(900000)) { $job.Process.Kill(); $job.Process.WaitForExit() }
    }
    $jobs
}
try {
    if (Test-Path $out) { Remove-Item $out -Recurse -Force }
    node "$root\acceptance\extend.mjs" @Only
    if ($LASTEXITCODE) { $failed++ }
    $cases = @(Get-ChildItem $out -Directory)
    $shell = (Get-Process -Id $PID).Path
    $builds = Start-Jobs $cases 'build' $shell { '-NoProfile -File "{0}\scripts\build.ps1" -Root "{1}"' -f $root, $args[0] }
    foreach ($build in $builds) {
        if ($build.Process.ExitCode) { $failed++; "FAIL to build $($build.Case.Name)"; Get-Content "$($build.Case.FullName)\build.*" -Tail 8 }
    }
    $built = @($builds | Where-Object { -not $_.Process.ExitCode } | ForEach-Object { $_.Case })
    foreach ($run in Start-Jobs $built 'walk' $exe { '--db :memory: --seed-pack "{0}\content\campus" scenario "{0}\walk.json"' -f $args[0] }) {
        if ($run.Process.ExitCode -eq 0) { "PASS built and walked: $($run.Case.Name)" }
        else { $failed++; "FAIL $($run.Case.Name)"; Get-Content "$($run.Case.FullName)\walk.err" -TotalCount 5 }
    }
} finally { [Console]::OutputEncoding = $console }
exit $failed
