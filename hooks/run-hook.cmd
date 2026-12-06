: << 'CMDBLOCK'
@echo off
REM Cross-platform polyglot wrapper for hook scripts.
REM On Windows: cmd.exe runs the batch portion, which finds and calls bash.
REM On Unix: the shell interprets this as a script (: is a no-op in sh/bash).
REM
REM Hook scripts use extensionless filenames (e.g. "session-start") so Claude
REM Code's Windows auto-detection does not prepend "bash" to a .sh path.
REM
REM Usage: run-hook.cmd <script-name> [args...]

if "%JUST_DEVELOP_NO_BASH%"=="1" exit /b 0

if "%~1"=="" (
    echo run-hook.cmd: missing script name >&2
    exit /b 1
)

setlocal
set "HOOK_DIR=%~dp0"
set "BASH_EXE="

if not "%ProgramFiles%"=="" if exist "%ProgramFiles%\Git\bin\bash.exe" set "BASH_EXE=%ProgramFiles%\Git\bin\bash.exe"
if not defined BASH_EXE if not "%ProgramFiles(x86)%"=="" if exist "%ProgramFiles(x86)%\Git\bin\bash.exe" set "BASH_EXE=%ProgramFiles(x86)%\Git\bin\bash.exe"
if not defined BASH_EXE if not "%LOCALAPPDATA%"=="" if exist "%LOCALAPPDATA%\Programs\Git\bin\bash.exe" set "BASH_EXE=%LOCALAPPDATA%\Programs\Git\bin\bash.exe"

if not defined BASH_EXE if defined SystemRoot for /f "delims=" %%B in ('"%SystemRoot%\System32\where.exe" $PATH:bash 2^>nul') do call :pick_bash "%%B"

if not defined BASH_EXE exit /b 0

"%BASH_EXE%" "%HOOK_DIR%%~1" %2 %3 %4 %5 %6 %7 %8 %9
exit /b %ERRORLEVEL%

:pick_bash
if defined BASH_EXE exit /b 0
if "%~x1"=="" exit /b 0
set "CAND_DIR=%~dp1"
if /i "%CAND_DIR%"=="%SystemRoot%\System32\" exit /b 0
if /i "%CAND_DIR%"=="%SystemRoot%\Sysnative\" exit /b 0
if /i "%CAND_DIR%"=="%LOCALAPPDATA%\Microsoft\WindowsApps\" exit /b 0
if /i "%CAND_DIR:~-23%"=="\Microsoft\WindowsApps\" exit /b 0
set "BASH_EXE=%~1"
exit /b 0
CMDBLOCK

if [ "${JUST_DEVELOP_NO_BASH:-}" = "1" ]; then
  exit 0
fi

if [ $# -lt 1 ]; then
  printf 'run-hook.cmd: missing script name\n' >&2
  exit 1
fi

case "$0" in
  */*|*\\*) SCRIPT_DIR="${0%[/\\]*}" ;;
  *) SCRIPT_DIR="." ;;
esac
[ -z "$SCRIPT_DIR" ] && SCRIPT_DIR="/"
SCRIPT_NAME="$1"
shift

PLUGIN_ROOT="${PLUGIN_ROOT:-${SCRIPT_DIR}/..}"
export PLUGIN_ROOT

if [ -n "${BASH:-}" ] && [ "${BASH##*/}" != "sh" ]; then
  shell="$BASH"
elif command -v bash >/dev/null 2>&1; then
  shell="$(command -v bash)"
elif [ -x /bin/bash ]; then
  shell="/bin/bash"
elif [ -x /usr/bin/bash ]; then
  shell="/usr/bin/bash"
else
  exit 0
fi

exec "$shell" "${SCRIPT_DIR}/${SCRIPT_NAME}" "$@"
