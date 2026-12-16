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

$common = @("--noconfirm", "--clean", "--windowed", "--icon", "build_tools\app.ico",
            "--exclude-module", "numpy", "--exclude-module", "tkinter",
            "--workpath", "build", "--distpath", "dist")

# cartella per l'installer
& $py -m PyInstaller @common --name SchemaCAD run.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller (cartella) non riuscito" }

# versione portable: un unico .exe
& $py -m PyInstaller @common --onefile --name SchemaCAD_portable run.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller (portable) non riuscito" }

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
