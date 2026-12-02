# Swaga — one-click test runners (Windows)
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("smoke", "selenium", "locust", "postman", "all")]
    [string]$Mode
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "fashion-store\backend"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"
$PostmanCollection = Join-Path $Root "docs\kursovaya\postman\Swaga.postman_collection.json"
$SiteUrl = if ($env:SITE_PUBLIC_URL) { $env:SITE_PUBLIC_URL.TrimEnd("/") } else { "http://127.0.0.1:5000" }

function Write-Ru([string]$msg, [string]$color = "White") {
    Write-Host $msg -ForegroundColor $color
}

function Find-Python {
    foreach ($cmd in @("py -3", "python", "python3")) {
        try {
            $parts = $cmd -split " "
            $exe = $parts[0]
            $verArgs = @($parts | Select-Object -Skip 1) + @("--version")
            $out = & $exe @verArgs 2>&1 | Out-String
            if ($LASTEXITCODE -eq 0 -or $out -match "Python 3") {
                # Skip Microsoft Store stub that only prints "Python"
                if ($out -match "Python 3\.\d+") { return $cmd }
            }
        } catch { }
    }
    return $null
}

function Ensure-Venv {
    if (-not (Test-Path $Backend)) {
        Write-Ru "[ошибка] Нет папки $Backend" "Red"
        exit 1
    }

    if (-not (Test-Path $VenvPython)) {
        $py = Find-Python
        if (-not $py) {
            Write-Ru "[ошибка] Python 3 не найден. Установите с python.org (Add to PATH)" "Red"
            Write-Ru "или: winget install Python.Python.3.12" "Yellow"
            exit 1
        }
        Write-Ru "[..] Создаю .venv ($py)..." "Yellow"
        $parts = $py -split " "
        if ($parts.Count -gt 1) { & $parts[0] $parts[1] -m venv "$Backend\.venv" }
        else { & $parts[0] -m venv "$Backend\.venv" }
        if (-not (Test-Path $VenvPython)) {
            Write-Ru "[ошибка] Не удалось создать .venv" "Red"
            exit 1
        }
    }

    Write-Ru "[..] pip install (requirements + dev)..." "Yellow"
    & $VenvPython -m pip install --upgrade pip --quiet
    & $VenvPython -m pip install -r "$Backend\requirements.txt" -r "$Backend\requirements-dev.txt" --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Ru "[ошибка] pip install не удался" "Red"
        exit 1
    }
    Write-Ru "[ok] Используем: $VenvPython" "Green"
}

function Test-SiteUp {
    try {
        $r = Invoke-WebRequest -Uri "$SiteUrl/api/health" -UseBasicParsing -TimeoutSec 5
        return ($r.StatusCode -eq 200)
    } catch {
        return $false
    }
}

function Require-Site {
    if (-not (Test-SiteUp)) {
        Write-Ru "[ошибка] Стенд не отвечает: $SiteUrl" "Red"
        Write-Ru "Сначала запустите start.bat (или задайте SITE_PUBLIC_URL)." "Yellow"
        exit 1
    }
    Write-Ru "[ok] Стенд доступен: $SiteUrl" "Green"
}

function Invoke-Smoke {
    Write-Ru ""
    Write-Ru "=== Дымовые тесты pytest (tests/test_smoke.py) ===" "Cyan"
    Push-Location $Backend
    try {
        & $VenvPython -m pytest -v tests\test_smoke.py
        return $LASTEXITCODE
    } finally {
        Pop-Location
    }
}

function Invoke-Selenium {
    Write-Ru ""
    Write-Ru "=== Selenium E2E (Edge headless) ===" "Cyan"
    Require-Site
    $env:SITE_PUBLIC_URL = $SiteUrl
    Push-Location $Backend
    try {
        & $VenvPython -m pytest -v tests\e2e\test_selenium_ui.py
        return $LASTEXITCODE
    } finally {
        Pop-Location
    }
}

function Invoke-Locust {
    Write-Ru ""
    Write-Ru "=== Locust (headless, 30с, 10 users) ===" "Cyan"
    Require-Site
    $Reports = Join-Path $Backend "reports"
    if (-not (Test-Path $Reports)) { New-Item -ItemType Directory -Path $Reports | Out-Null }
    Push-Location $Backend
    try {
        & $VenvPython -m locust -f tests\load\locustfile.py --host $SiteUrl `
            --headless -u 10 -r 2 -t 30s --csv "reports\load"
        return $LASTEXITCODE
    } finally {
        Pop-Location
    }
}

function Invoke-Postman {
    Write-Ru ""
    Write-Ru "=== HTTP-проверки как в Postman-коллекции ===" "Cyan"
    Require-Site
    if (-not (Test-Path $PostmanCollection)) {
        Write-Ru "[!] Коллекция не найдена: $PostmanCollection" "Yellow"
    } else {
        Write-Ru "[ok] Коллекция: $PostmanCollection" "Green"
        Write-Ru "    (можно открыть в Postman → Import)" "DarkGray"
    }

    $paths = @("/api/health", "/", "/catalog", "/login", "/admin")
    $fail = 0
    foreach ($p in $paths) {
        try {
            # AllowRedirect=$false so /admin redirect is visible
            $r = Invoke-WebRequest -Uri "$SiteUrl$p" -UseBasicParsing -TimeoutSec 10 -MaximumRedirection 0 -ErrorAction SilentlyContinue
            $code = [int]$r.StatusCode
        } catch {
            if ($_.Exception.Response) {
                $code = [int]$_.Exception.Response.StatusCode
            } else {
                Write-Ru "  FAIL  $p  ($($_.Exception.Message))" "Red"
                $fail++
                continue
            }
        }
        $ok = $false
        if ($p -eq "/admin") {
            $ok = ($code -in 302, 401, 403)
        } else {
            $ok = ($code -eq 200)
        }
        if ($ok) {
            Write-Ru "  OK    $p  → $code" "Green"
        } else {
            Write-Ru "  FAIL  $p  → $code" "Red"
            $fail++
        }
    }

    if ($fail -eq 0) {
        Write-Ru "[ok] Все маршруты коллекции ответили как ожидалось" "Green"
        return 0
    }
    Write-Ru "[ошибка] Провалено проверок: $fail" "Red"
    return 1
}

Write-Ru ""
Write-Ru "========================================" "Cyan"
Write-Ru "  Swaga — тесты: $Mode" "Cyan"
Write-Ru "========================================" "Cyan"

Ensure-Venv

$code = 0
switch ($Mode) {
    "smoke" { $code = Invoke-Smoke }
    "selenium" { $code = Invoke-Selenium }
    "locust" { $code = Invoke-Locust }
    "postman" { $code = Invoke-Postman }
    "all" {
        $code = Invoke-Smoke
        if ($code -ne 0) { break }
        if (Test-SiteUp) {
            $c2 = Invoke-Selenium
            if ($c2 -ne 0) { $code = $c2 }
            $c3 = Invoke-Postman
            if ($c3 -ne 0) { $code = $c3 }
            $c4 = Invoke-Locust
            if ($c4 -ne 0) { $code = $c4 }
        } else {
            Write-Ru ""
            Write-Ru "[!] Стенд не запущен — Selenium / Postman / Locust пропущены." "Yellow"
            Write-Ru "    Запустите start.bat, затем test-selenium.bat / test-postman.bat / test-locust.bat" "Yellow"
        }
    }
}

Write-Ru ""
if ($code -eq 0) {
    Write-Ru "Готово. Exit code: 0" "Green"
} else {
    Write-Ru "Есть ошибки. Exit code: $code" "Red"
}
exit $code
