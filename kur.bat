@echo off
chcp 65001 >nul
rem İnternetten inen dosyalardaki "engellendi" işaretini kaldır (Windows Güvenliği uyarısı çıkmasın)
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -LiteralPath '%~dp0' -Recurse -File | Unblock-File" 2>nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kur.ps1" %*
pause
