@echo off
setlocal
REM ================================================================
REM  ThermoRTC - Construction complete : .exe puis installateur
REM  A executer sur Windows. Necessite Python (voir COMMENT_CREER_LE_EXE.md)
REM  et Inno Setup (gratuit) pour l'etape de l'installateur.
REM ================================================================

echo.
echo ==========================================================
echo  ETAPE 1/2 : construction de ThermoRTC.exe
echo ==========================================================
call build_exe.bat
if errorlevel 1 goto erreur

echo.
echo ==========================================================
echo  ETAPE 2/2 : creation de l'installateur (ThermoRTC_Setup.exe)
echo ==========================================================

REM Recherche d'Inno Setup (ISCC.exe) aux emplacements habituels
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if "%ISCC%"=="" (
    echo.
    echo [ATTENTION] Inno Setup n'est pas installe sur cet ordinateur.
    echo Telechargez-le gratuitement ici : https://jrsoftware.org/isdl.php
    echo puis relancez ce script.
    echo.
    echo L'executable ThermoRTC.exe est deja pret dans le dossier "dist"
    echo si vous voulez l'utiliser directement sans installateur.
    goto erreur
)

"%ISCC%" installer.iss
if errorlevel 1 goto erreur

echo.
echo ==========================================================
echo  TERMINE !
echo  Installateur pret dans : installateur\ThermoRTC_Setup.exe
echo  Ce fichier unique installe ThermoRTC comme un vrai logiciel :
echo  raccourci Bureau, Menu Demarrer, et desinstallation propre
echo  depuis "Applications et fonctionnalites".
echo ==========================================================
pause
exit /b 0

:erreur
echo.
echo Une erreur est survenue. Voir le message ci-dessus.
pause
exit /b 1
