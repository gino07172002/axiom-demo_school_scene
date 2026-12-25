# Takes the pictures of the visual acceptance: acceptance/out/shots/*.png. -School takes those of the
# rooms of a changed school instead (acceptance/extend.ps1), into its own folder.
# -Only classroom,desk takes the cameras whose names begin like that.
param([string]$School = '', [string[]]$Only = @(), [string]$To = '', [string[]]$Times = @('morning', 'noon', 'evening', 'night'), [int]$Width = 1600, [int]$Height = 900, [switch]$Release)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $root ("target\{0}\school.exe" -f $(if ($Release) { 'release' } else { 'debug' }))
$from = if ($School) { (Resolve-Path $School).Path } else { "$root\acceptance" }
$pack = if ($School) { "$from\content\campus" } else { "$root\content\campus" }
$out = if ($To) { $To } elseif ($School) { "$from\shots" } else { "$root\acceptance\out\shots" }
New-Item -ItemType Directory -Force $out | Out-Null
$env:SHOTS = if ($Only) { $Only -join ',' } else { $null }
if ($School) { node "$root\acceptance\shots.mjs" $from } else { node "$root\acceptance\shots.mjs" }
if ($LASTEXITCODE) { throw 'shots.mjs failed' }
foreach ($time in $Times) {
    & $exe --pack $pack snapshot --camera-script "$from\shots-$time.json" --out $out --width $Width --height $Height --start
    if ($LASTEXITCODE) { throw "snapshot failed ($LASTEXITCODE)" }
}
