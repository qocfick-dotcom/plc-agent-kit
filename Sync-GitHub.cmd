@echo off
setlocal
pushd "%~dp0" || exit /b 1
py -3 -B tools\publish.py --push
set "result=%errorlevel%"
popd
if not "%result%"=="0" if not defined PLC_KIT_NONINTERACTIVE pause
exit /b %result%
