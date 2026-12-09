@echo off
title PythonGame - Baslat
cd /d "%~dp0"

echo ==========================================
echo          PYTHONGAME BASLATILIYOR
echo ==========================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON=py -3"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo HATA: Python bulunamadi.
        echo Python 3.10 veya daha yeni bir surum kurup tekrar deneyin.
        echo https://www.python.org/downloads/
        pause
        exit /b 1
    )
    set "PYTHON=python"
)

echo Gerekli kutuphaneler kontrol ediliyor...
%PYTHON% -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo HATA: Pygame kurulumu tamamlanamadi.
    echo Internet baglantisini ve Python kurulumunu kontrol edin.
    pause
    exit /b 1
)

echo.
echo Oyun aciliyor...
%PYTHON% main.py
if errorlevel 1 (
    echo.
    echo Oyun bir hata nedeniyle kapandi. Yukaridaki hata mesajini paylas.
    pause
)
