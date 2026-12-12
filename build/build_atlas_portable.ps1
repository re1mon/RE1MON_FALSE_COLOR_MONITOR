$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$SourceRoot = Join-Path $ProjectRoot 'src'
$ReleaseRoot = Join-Path $ProjectRoot 'dist\RE1MON_ATLAS_FALSE_COLOR'
$Icon = Join-Path $ProjectRoot 'assets\RE1MON_ATLAS_FALSE_COLOR.ico'
$UiData = (Join-Path $SourceRoot 'atlas_ui.html') + ';.'
$ScopesData = (Join-Path $SourceRoot 'scopes_ui.html') + ';.'
$EntryPoint = Join-Path $SourceRoot 'atlas_standalone.py'

python -m PyInstaller --noconfirm --clean --onedir --windowed `
  --name RE1MON_ATLAS_FALSE_COLOR `
  --icon $Icon `
  --add-data $UiData `
  --add-data $ScopesData `
  $EntryPoint

Copy-Item -LiteralPath (Join-Path $ProjectRoot 'VERSION.txt'),(Join-Path $ProjectRoot 'CHANGELOG.md'),(Join-Path $ProjectRoot 'THIRD_PARTY_NOTICES.txt'),(Join-Path $ProjectRoot 'assets\RE1MON_ATLAS_FALSE_COLOR.ico') -Destination $ReleaseRoot -Force
Write-Host "Portable folder created at: $ReleaseRoot"
