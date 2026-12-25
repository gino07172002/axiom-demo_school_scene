# Rebuilds the campus from its descriptions. -Kit also rebuilds the models in Blender (about 20 s);
# -Kit -Only a,b rebuilds just those modules.
param([switch]$Kit, [string[]]$Only = @(), [switch]$Release)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\env.ps1"
$blender = 'D:\rust_learn\.tools\blender\blender-4.5.3-windows-x64\blender.exe'
if ($Kit) {
    & $blender -b --factory-startup --python-exit-code 1 -P "$root\blender\kit.py" -- "$root\content\campus" @Only |
        Select-String -Pattern '^KIT|Error|assert'
    if ($LASTEXITCODE) { throw "Blender failed ($LASTEXITCODE)" }
}
$profileArgs = if ($Release) { @('--release') } else { @() }
Push-Location $root
try {
    cargo run -q -p school-build @profileArgs -- $root
    if ($LASTEXITCODE) { throw "school-build failed ($LASTEXITCODE)" }
} finally { Pop-Location }
