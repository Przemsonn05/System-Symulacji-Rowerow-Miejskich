# Paczka do oddania prowadzacemu (jeden plik zip).
#
#   ./tools/pakuj_zip.ps1                      # raport (HTML + MD), kod, testy, notebooki, dokumentacja
#   ./tools/pakuj_zip.ps1 -ZDanymi             # + processed/ (ok. 100 MB): pozwala przeliczyc analizy bez zbierania danych
#   ./tools/pakuj_zip.ps1 -ZAplikacja3D        # + unity/Build (wizualizacja 3D, ok. 160 MB przed kompresja)
#
# Wynik: dist/Veturilo_symulacja.zip. Przed pakowaniem warto przeliczyc wyniki: python -m src.business
param(
    [switch]$ZDanymi,
    [switch]$ZAplikacja3D,
    [string]$Out = 'dist/Veturilo_symulacja.zip'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$python = Join-Path $root '.venv\Scripts\python.exe'

$stage = Join-Path $root 'dist\_paczka'
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory -Force $stage | Out-Null

# raport w HTML (obrazy wbudowane - otwiera sie bez internetu; w przegladarce: Drukuj -> Zapisz jako PDF)
& $python -X utf8 tools/md_to_html.py RAPORT_KONCOWY.md docs/biznes/RAPORT_BIZNESOWY.md docs/PREZENTACJA.md --out $stage
if ($LASTEXITCODE -ne 0) { throw 'Konwersja raportu nie powiodla sie' }

$items = @('RAPORT_KONCOWY.md', 'README.md', 'run_all.ps1', 'collect.py', 'requirements.txt',
           'requirements-simulation.txt', 'requirements-simulation.lock.txt',
           'src', 'tests', 'notebooks', 'docs', 'tools', '.github',
           'unity/Assets', 'unity/Packages', 'unity/ProjectSettings', 'unity/README.md')
if ($ZDanymi) { $items += 'processed' }
if ($ZAplikacja3D) { $items += 'unity/Build' }

foreach ($item in $items) {
    if (-not (Test-Path -LiteralPath $item)) { Write-Host "  (brak: $item)"; continue }
    $dest = Join-Path $stage $item
    New-Item -ItemType Directory -Force (Split-Path -Parent $dest) | Out-Null
    if ((Get-Item -LiteralPath $item).PSIsContainer) {
        # robocopy: bez __pycache__, checkpointow notebookow i plikow tymczasowych
        robocopy $item $dest /E /NFL /NDL /NJH /NJS /NP /XD __pycache__ .ipynb_checkpoints Library Temp Logs obj /XF *.pyc | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "Kopiowanie $item nie powiodlo sie (robocopy $LASTEXITCODE)" }
    } else {
        Copy-Item -LiteralPath $item -Destination $dest
    }
}
$global:LASTEXITCODE = 0

$outPath = Join-Path $root $Out
New-Item -ItemType Directory -Force (Split-Path -Parent $outPath) | Out-Null
if (Test-Path $outPath) { Remove-Item -Force $outPath }
# zip z ukosnikami '/' (Compress-Archive w PowerShell 5.1 zapisuje '\', co psuje rozpakowanie poza Windows)
& $python -X utf8 -c "import shutil, sys; shutil.make_archive(sys.argv[1][:-4], 'zip', sys.argv[2])" $outPath $stage
if ($LASTEXITCODE -ne 0) { throw 'Pakowanie zip nie powiodlo sie' }
Remove-Item -Recurse -Force $stage
$mb = (Get-Item $outPath).Length / 1MB
Write-Host ("Gotowe: {0} ({1:N1} MB)" -f $Out, $mb)
Write-Host 'W srodku: RAPORT_KONCOWY.html (otworz w przegladarce), RAPORT_BIZNESOWY.html, PREZENTACJA.html, kod i dokumentacja.'
