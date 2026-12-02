@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Swaga — Selenium E2E (Edge)
echo.
echo  Selenium UI: tests\e2e\test_selenium_ui.py
echo  Нужен запущенный стенд (start.bat) или SITE_PUBLIC_URL.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-tests.ps1" -Mode selenium
echo.
pause
