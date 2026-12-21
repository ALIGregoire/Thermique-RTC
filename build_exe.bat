@echo off
REM ============================================================
REM  ThermoRTC - Construction de l'executable Windows (.exe)
REM  A executer sur un ordinateur Windows, avec Python installe.
REM ============================================================

echo.
echo === Etape 1/3 : Installation des dependances ===
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 goto erreur

echo.
echo === Etape 2/3 : Nettoyage des anciennes constructions ===
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist ThermoRTC.spec del /q ThermoRTC.spec

echo.
echo === Etape 3/3 : Construction de ThermoRTC.exe ===
python -m PyInstaller ^
    --name "ThermoRTC" ^
    --windowed ^
    --onefile ^
    --icon "assets\icon.ico" ^
    --add-data "data;data" ^
    --add-data "ui\style.qss;ui" ^
    --add-data "assets;assets" ^
    --collect-all qtawesome ^
    --noconfirm ^
    --clean ^
    main.py

if errorlevel 1 goto erreur

echo.
echo ============================================================
echo  Termine ! Votre executable se trouve dans : dist\ThermoRTC.exe
echo  Vous pouvez copier ce seul fichier et le distribuer.
echo ============================================================
pause
exit /b 0

:erreur
echo.
echo Une erreur est survenue pendant la construction. Voir le
echo message ci-dessus pour plus de details.
pause
exit /b 1
