param([string]$Blender = "$env:ProgramFiles\Blender Foundation\Blender 5.2\blender.exe")
$ErrorActionPreference = 'Stop'
$testDir = Join-Path ([IO.Path]::GetTempPath()) ("cppblend-" + [guid]::NewGuid().ToString("N"))
$old = @{}
foreach ($key in 'MG_TEST','TEMP','TMP','BLENDER_USER_SCRIPTS','BLENDER_USER_CONFIG') {
    $old[$key] = [Environment]::GetEnvironmentVariable($key,'Process')
}
try {
    $env:MG_TEST = $testDir
    $env:BLENDER_USER_SCRIPTS = Join-Path $testDir 'scripts'
    $env:BLENDER_USER_CONFIG = Join-Path $testDir 'config'
    New-Item -ItemType Directory -Path (Join-Path $env:BLENDER_USER_SCRIPTS 'addons') -Force | Out-Null
    $env:TEMP = $testDir
    $env:TMP = $testDir
    Write-Output "Test Blender : $testDir"
    & $Blender --factory-startup --python-exit-code 1 -P (Join-Path $PSScriptRoot 'MotionBridgeV2\test_roundtrip.py')
    if ($LASTEXITCODE -ne 0 -or !(Test-Path (Join-Path $testDir 'tests.json'))) {
        throw "Échec du test. Voir $testDir\result.log"
    }
    Get-Content (Join-Path $testDir 'tests.json')
} finally {
    foreach ($key in $old.Keys) {
        [Environment]::SetEnvironmentVariable($key,$old[$key],'Process')
    }
}
