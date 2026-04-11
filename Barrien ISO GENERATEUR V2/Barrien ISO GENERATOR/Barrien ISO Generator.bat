@echo off
title Barrien ISO Generator
echo.
echo  BARRIEN ISO GENERATOR
echo  =====================
echo.

:: Verification admin
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERREUR] Executer en tant qu'administrateur.
    pause
    exit /b 1
)

set ADK=C:\Program Files (x86)\Windows Kits\10\Assessment and Deployment Kit
set DTOOLS=%ADK%\Deployment Tools
set COPYPE="%ADK%\Windows Preinstallation Environment\copype.cmd"
set MAKEMEDIA="%ADK%\Windows Preinstallation Environment\MakeWinPEMedia.cmd"

:: [1] Nettoyage DISM
echo [1/7] Nettoyage DISM...
dism /cleanup-wim >nul 2>&1
echo  OK

:: [2] Suppression ancienne session
echo [2/7] Preparation C:\winpe64...
if exist C:\winpe64 (
    echo  Suppression ancien C:\winpe64...
    rmdir /s /q C:\winpe64
)
echo  OK

:: [3] copype avec chemin complet + PATH ADK
echo [3/7] Creation environnement WinPE...
call "%DTOOLS%\DandISetEnv.bat" >nul 2>&1
call %COPYPE% amd64 C:\winpe64
if not exist C:\winpe64\media\sources\boot.wim (
    echo [ERREUR] copype a echoue - boot.wim introuvable
    pause
    exit /b 1
)
echo  OK - C:\winpe64 cree

:: [4] Montage boot.wim
echo [4/7] Montage boot.wim...
dism /mount-image /imagefile:C:\winpe64\media\sources\boot.wim /index:1 /mountdir:C:\winpe64\mount
if %errorlevel% neq 0 (
    echo [ERREUR] Montage DISM echoue
    dism /cleanup-wim
    pause
    exit /b 1
)
echo  OK - monte

:: [5] Copie scripts
echo [5/7] Copie scripts depuis C:\SCRIPT...
if exist C:\SCRIPT\startnet.cmd  copy /y C:\SCRIPT\startnet.cmd  C:\winpe64\mount\Windows\System32\ >nul
if exist C:\SCRIPT\install.cmd   copy /y C:\SCRIPT\install.cmd   C:\winpe64\mount\Windows\System32\ >nul
if exist C:\SCRIPT\diskpart.cmd  copy /y C:\SCRIPT\diskpart.cmd  C:\winpe64\mount\Windows\System32\ >nul
if exist C:\SCRIPT\autounattend.xml copy /y C:\SCRIPT\autounattend.xml C:\winpe64\media\ >nul
echo  OK

:: [5b] Copie ISO Windows
echo [5b/7] Copie ISO depuis C:\SCRIPT\ISO...
if exist C:\SCRIPT\ISO\ (
    if not exist C:\winpe64\media\Windows\ mkdir C:\winpe64\media\Windows\
    xcopy C:\SCRIPT\ISO\* C:\winpe64\media\Windows\ /E /H /K /Y /Q
    echo  OK
) else (
    echo  AVERTISSEMENT : C:\SCRIPT\ISO\ vide ou absent
)

:: [6] Commit et demontage
echo [6/7] Commit et demontage...
dism /unmount-wim /mountdir:C:\winpe64\mount /commit
if %errorlevel% neq 0 (
    echo [ERREUR] Commit echoue
    dism /cleanup-wim
    pause
    exit /b 1
)
dism /cleanup-wim >nul 2>&1
echo  OK

:: [7] Creation ISO
echo [7/7] Creation ISO finale...
call %MAKEMEDIA% /ISO C:\winpe64 C:\winpe64\WinPE.iso
if %errorlevel% neq 0 (
    echo [ERREUR] MakeWinPEMedia a echoue
    pause
    exit /b 1
)

echo.
echo ========================================
echo  ISO creee : C:\winpe64\WinPE.iso
echo ========================================
echo.
exit