$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m unittest -v
if ($LASTEXITCODE -ne 0) { throw "Unit tests failed" }
& $python -m PyInstaller --noconfirm --onefile --windowed --name BlackCat --icon assets/cat.ico --add-data "assets;assets" --log-level WARN desktop.py
if ($LASTEXITCODE -ne 0) { throw "Packaging failed" }
$exe = Join-Path $PSScriptRoot "dist\BlackCat.exe"
$check = Start-Process -FilePath $exe -ArgumentList '--self-test' -WindowStyle Hidden -PassThru
if (-not $check.WaitForExit(60000)) { throw "Timed out waiting for packaged smoke test" }
if ($check.ExitCode -ne 0) { throw "Packaged smoke test failed with exit code $($check.ExitCode)" }
Get-Item -LiteralPath $exe | Select-Object FullName,Length
