# Installer skill website-cloner (Windows PowerShell).
# Meneruskan semua argumen ke pasang.py. Contoh: .\pasang.ps1 --semua
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (Get-Command py -ErrorAction SilentlyContinue) {
    py pasang.py @args
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    python pasang.py @args
} else {
    Write-Error "Python tidak ditemukan. Pasang Python 3.9+ dari https://www.python.org/ lalu ulangi."
    exit 1
}
exit $LASTEXITCODE
