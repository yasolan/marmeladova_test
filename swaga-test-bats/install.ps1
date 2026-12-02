# Скачивает батники тестов Swaga в C:\Users\batma\Projects\kurscach
$ErrorActionPreference = "Stop"
$Dest = "C:\Users\batma\Projects\kurscach"
if (-not (Test-Path $Dest)) {
    throw "Нет папки $Dest — поправь путь `$Dest в скрипте"
}

# Ветка с файлами (после merge в main можно заменить на main)
$Ref = "cursor/swaga-test-bats-54f5"
$Base = "https://raw.githubusercontent.com/yasolan/marmeladova_test/$Ref/swaga-test-bats"

$files = @(
    "run-tests.ps1",
    "test-smoke.bat",
    "test-selenium.bat",
    "test-postman.bat",
    "test-locust.bat",
    "test-all.bat"
)

Write-Host "Качаю в $Dest ..." -ForegroundColor Cyan
foreach ($f in $files) {
    $url = "$Base/$f"
    $out = Join-Path $Dest $f
    Write-Host "  $f"
    Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing
}

Write-Host ""
Write-Host "Готово:" -ForegroundColor Green
Get-ChildItem $Dest -File | Where-Object { $_.Name -like "test-*.bat" -or $_.Name -eq "run-tests.ps1" } |
    Format-Table Name, Length, LastWriteTime -AutoSize
Write-Host "Дальше: start.bat  →  test-smoke.bat" -ForegroundColor Cyan
explorer $Dest
