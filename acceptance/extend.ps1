# Changes copies of the school's descriptions and looks whether they build, can be walked through,
# or are refused (docs/ACCEPTANCE.md, A1). The changed schools stay in acceptance/out/extend.
param([string[]]$Only = @())
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$out = "$root\acceptance\out\extend"
$exe = "$root\target\debug\school.exe"
$console = [Console]::OutputEncoding
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$failed = 0
try {
    if (Test-Path $out) { Remove-Item $out -Recurse -Force }
    node "$root\acceptance\extend.mjs" @Only
    if ($LASTEXITCODE) { $failed++ }
    $runs = foreach ($case in Get-ChildItem $out -Directory) {
        "--- $($case.Name)" | Out-Host
        & "$root\scripts\build.ps1" -Root $case.FullName | Out-Host
        $arguments = '--db :memory: --seed-pack "{0}\content\campus" scenario "{0}\walk.json"' -f $case.FullName
        $process = Start-Process $exe $arguments -NoNewWindow -PassThru `
            -RedirectStandardOutput "$($case.FullName)\walk.out" -RedirectStandardError "$($case.FullName)\walk.err"
        $null = $process.Handle # keeps the exit code readable
        [pscustomobject]@{ Name = $case.Name; Folder = $case.FullName; Process = $process }
    }
    foreach ($run in $runs) {
        if (-not $run.Process.WaitForExit(120000)) { $run.Process.Kill(); $run.Process.WaitForExit() }
        if ($run.Process.ExitCode -eq 0) { "PASS built and walked: $($run.Name)" }
        else { $failed++; "FAIL $($run.Name)"; Get-Content "$($run.Folder)\walk.err" -TotalCount 5 }
    }
} finally { [Console]::OutputEncoding = $console }
exit $failed
