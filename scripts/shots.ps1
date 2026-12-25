# Takes the pictures of the visual acceptance: acceptance/out/shots/*.png.
param([string[]]$Times = @('morning', 'night'), [int]$Width = 1600, [int]$Height = 900, [switch]$Release)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $root ("target\{0}\school.exe" -f $(if ($Release) { 'release' } else { 'debug' }))
$out = Join-Path $root 'acceptance\out\shots'
New-Item -ItemType Directory -Force $out | Out-Null
node "$root\acceptance\shots.mjs"
if ($LASTEXITCODE) { throw 'shots.mjs failed' }
foreach ($time in $Times) {
    & $exe --pack "$root\content\campus" snapshot --camera-script "$root\acceptance\shots-$time.json" --out $out --width $Width --height $Height --start
    if ($LASTEXITCODE) { throw "snapshot failed ($LASTEXITCODE)" }
}
