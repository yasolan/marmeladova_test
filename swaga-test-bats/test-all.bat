@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Swaga — все тесты
echo.
echo  1) smoke (pytest)
echo  2) если стенд поднят: selenium + postman + locust
echo  Сначала удобно: start.bat
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-tests.ps1" -Mode all
echo.
pause
