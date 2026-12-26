# Rebuilds the campus from its descriptions. -Kit also rebuilds the models in Blender (about 10 minutes);
# -Kit -Only a,b rebuilds just those modules. -Light bakes the light of the lamps again where a room,
# its models or its lamps changed (blender/light.py; -Kit does it too). Name plates and rooms the kit
# does not have yet are made and lit without being asked for. -Root builds the descriptions in another folder (acceptance/extend.ps1).
param([switch]$Kit, [string[]]$Only = @(), [switch]$Light, [switch]$Release, [string]$Root = '')
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
if (-not $Root) { $Root = $repo }
. "$PSScriptRoot\env.ps1"
$blender = 'D:\rust_learn\.tools\blender\blender-4.5.3-windows-x64\blender.exe'
function Models($names) {
    # Names of rooms are Japanese; Blender reads its arguments as UTF-8 only from a file.
    $list = "$Root\content\campus\wanted.txt"
    [IO.File]::WriteAllLines($list, [string[]]@($names))
    & $blender -b --factory-startup --python-exit-code 1 -P "$repo\blender\kit.py" -- "$Root\content\campus" "@$list" |
        Select-String -Pattern '^KIT|Error|assert' | ForEach-Object { $_.Line }
    $failed = $LASTEXITCODE
    Remove-Item $list
    if ($failed) { throw "Blender failed ($failed)" }
}
function Lamps {
    & $blender -b --factory-startup --python-exit-code 1 -P "$repo\blender\light.py" -- "$Root\content\campus" $Root |
        Select-String -Pattern '^LIGHT|Error|assert' | ForEach-Object { $_.Line }
    if ($LASTEXITCODE) { throw "Blender failed ($LASTEXITCODE)" }
}
if ($Kit) { Models $Only }
if ($Kit -or $Light) { Lamps }
$folder = if ($Release) { 'release' } else { 'debug' }
$tool = "$repo\target\$folder\school-build.exe"
Push-Location $repo
try {
    $profileArgs = if ($Release) { @('--release') } else { @() }
    cargo build -q -p school-build @profileArgs
    if ($LASTEXITCODE) { throw "cargo failed ($LASTEXITCODE)" }
    $console = [Console]::OutputEncoding
    [Console]::OutputEncoding = [Text.Encoding]::UTF8
    # What the tool says about missing name plates is no failure, also where a caller redirects it.
    $ErrorActionPreference = 'Continue'
    try {
        $said = @(& $tool $Root)
        if ($LASTEXITCODE -eq 3 -and -not ($said[-1] -split ',' | Where-Object { $_ -notlike 'sign.*' })) {
            "making $($said[-1])"
            Models ($said[-1] -split ',')
            $said = @(& $tool $Root)
        }
        if ($LASTEXITCODE -eq 4) {
            'baking the light of rooms that have none'
            Lamps
            $said = @(& $tool $Root)
        }
        $said
    } finally { [Console]::OutputEncoding = $console; $ErrorActionPreference = 'Stop' }
    if ($LASTEXITCODE) { throw "school-build refused ($LASTEXITCODE)" }
} finally { Pop-Location }
