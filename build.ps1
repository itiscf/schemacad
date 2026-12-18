# Crea la versione portable (un solo .exe) e la cartella per l'installer.
# Uso:  powershell -ExecutionPolicy Bypass -File build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
    .venv\Scripts\python -m pip install PySide6 pyinstaller
}
$py = ".venv\Scripts\python.exe"

& $py tests\test_fase1.py
if ($LASTEXITCODE -ne 0) { throw "Test falliti" }
& $py tests\test_fase2.py
if ($LASTEXITCODE -ne 0) { throw "Test falliti" }
& $py tests\test_fase3.py
if ($LASTEXITCODE -ne 0) { throw "Test falliti" }
& $py tests\test_fase4.py
if ($LASTEXITCODE -ne 0) { throw "Test falliti" }
& $py tests\test_export.py
if ($LASTEXITCODE -ne 0) { throw "Test falliti" }

& $py build_tools\make_icon.py

# cartella per l'installer e versione portable (un solo .exe), con le licenze e senza le parti
# di Qt non usate: vedi build_tools\schemacad_build.spec
& $py -m PyInstaller --noconfirm --clean --workpath build --distpath dist build_tools\schemacad_build.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller non riuscito" }
if (Get-ChildItem dist\SchemaCAD -Recurse -Filter "*VirtualKeyboard*") { throw "Qt Virtual Keyboard (GPL) incluso per errore" }

# installer (se Inno Setup 6 è installato)
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
          "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    & $iscc build_tools\installer.iss
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup non riuscito" }
    Write-Host "Installer creato in dist\"
} else {
    Write-Host "Inno Setup 6 non trovato: installer non creato (portable e cartella sono in dist\)."
}
