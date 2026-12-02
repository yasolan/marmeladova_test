@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Swaga — Locust (нагрузка)
echo.
echo  Locust: tests\load\locustfile.py (headless 30с)
echo  Нужен запущенный стенд (start.bat) или SITE_PUBLIC_URL.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-tests.ps1" -Mode locust
echo.
pause
