@echo off
setlocal

rem Pin the image tag in real use (e.g. redgate/flyway:<version>)
set "IMAGE=redgate/flyway"
set "ROOT=%~dp0"
set "ROOT=%ROOT:~0,-1%"
set "TENANT="
set "OP="

echo Tenant:
echo   1: dantai_a
echo   2: dantai_b
set "NO="
set /p NO="> "
if "%NO%"=="1" set "TENANT=dantai_a"
if "%NO%"=="2" set "TENANT=dantai_b"
if "%TENANT%"=="" goto invalid

echo Command:
echo   1: info
echo   2: migrate
echo   3: baseline
echo   4: validate
echo   5: repair
set "NO="
set /p NO="> "
if "%NO%"=="1" set "OP=info"
if "%NO%"=="2" set "OP=migrate"
if "%NO%"=="3" set "OP=baseline"
if "%NO%"=="4" set "OP=validate"
if "%NO%"=="5" set "OP=repair"
if "%OP%"=="" goto invalid

set "YN="
set /p YN="%TENANT% : %OP%  OK? (y/n) > "
if /i not "%YN%"=="y" exit /b 0

docker run --rm -v "%ROOT%:/flyway/project" %IMAGE% -workingDirectory=/flyway/project -environment=%TENANT% %OP%
exit /b %ERRORLEVEL%

:invalid
echo Invalid number.
exit /b 1
