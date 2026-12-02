@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Swaga — дымовые тесты (pytest)
echo.
echo  Дымовые тесты: tests\test_smoke.py
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-tests.ps1" -Mode smoke
echo.
pause
