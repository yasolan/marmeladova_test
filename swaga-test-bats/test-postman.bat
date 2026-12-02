@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Swaga — Postman-маршруты (HTTP)
echo.
echo  Те же маршруты, что в Swaga.postman_collection.json
echo  Коллекция: docs\kursovaya\postman\Swaga.postman_collection.json
echo  Нужен запущенный стенд (start.bat).
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-tests.ps1" -Mode postman
echo.
pause
