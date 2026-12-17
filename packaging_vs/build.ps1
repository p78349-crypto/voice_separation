$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

python -m PyInstaller --noconfirm --onefile --windowed `
    --name VoiceSeparation `
    --collect-data demucs `
    --collect-submodules demucs `
    --hidden-import julius `
    --exclude-module matplotlib `
    --exclude-module PIL `
    --exclude-module pandas `
    --exclude-module IPython `
    --exclude-module pytest `
    --exclude-module PyQt6 `
    --exclude-module faster_whisper `
    --exclude-module ctranslate2 `
    --exclude-module transformers `
    gui.py

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$exe = Get-Item (Join-Path $root 'dist\VoiceSeparation.exe')
Write-Output ("Built: {0} ({1:N0} bytes)" -f $exe.FullName, $exe.Length)
