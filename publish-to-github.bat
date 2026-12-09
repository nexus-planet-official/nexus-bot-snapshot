@echo off
setlocal EnableExtensions

cd /d "%~dp0"
if errorlevel 1 goto :failed

set "EXPECTED_REMOTE=https://github.com/nexus-planet-official/nexus-bot-snapshot.git"
set "WORKTREE=%TEMP%\nexus-bot-publish-%RANDOM%-%RANDOM%"

where git >nul 2>&1
if errorlevel 1 (
    echo ERROR: Git is not installed or is not on PATH.
    goto :failed
)

if exist "%WORKTREE%" (
    echo ERROR: Temporary work folder already exists:
    echo %WORKTREE%
    goto :failed
)

echo Cloning the destination repository to a temporary work folder...
git clone "%EXPECTED_REMOTE%" "%WORKTREE%"
if errorlevel 1 goto :failed

echo.
echo Copying project files while excluding secrets and local runtime data...
robocopy "%~dp0." "%WORKTREE%" /E /R:2 /W:1 /XD ".git" "__pycache__" ".venv" "venv" ".pytest_cache" /XF ".env" ".env.*" "*.db" "*.sqlite" "*.sqlite3" "*.log" "warnings.json" "suggestions.json" "giveaways.json"
if errorlevel 8 goto :failed

if exist "%~dp0.env.example" (
    copy /y "%~dp0.env.example" "%WORKTREE%\.env.example" >nul
    if errorlevel 1 goto :failed
)

git -C "%WORKTREE%" add -A
if errorlevel 1 goto :failed

set "UNSAFE_ENV="
for /f "delims=" %%F in ('git -C "%WORKTREE%" ls-files ^| findstr /i /r /c:"^\.env$" /c:"^\.env\..*"') do if /i not "%%F"==".env.example" set "UNSAFE_ENV=1"
if defined UNSAFE_ENV goto :blocked_secrets

set "UNSAFE_RUNTIME_DATA="
for /f "delims=" %%F in ('git -C "%WORKTREE%" ls-files') do (
    if /i "%%F"=="data/warnings.json" set "UNSAFE_RUNTIME_DATA=1"
    if /i "%%F"=="data/suggestions.json" set "UNSAFE_RUNTIME_DATA=1"
    if /i "%%F"=="data/giveaways.json" set "UNSAFE_RUNTIME_DATA=1"
    if /i "%%~xF"==".db" set "UNSAFE_RUNTIME_DATA=1"
    if /i "%%~xF"==".sqlite" set "UNSAFE_RUNTIME_DATA=1"
    if /i "%%~xF"==".sqlite3" set "UNSAFE_RUNTIME_DATA=1"
)
if defined UNSAFE_RUNTIME_DATA goto :blocked_runtime_data

echo.
echo Files selected for upload:
git --no-pager -C "%WORKTREE%" status --short
echo.
echo Commit summary:
git --no-pager -C "%WORKTREE%" diff --cached --stat
echo.
echo The temporary clone uses the destination repository's hash format and
echo preserves existing remote commits. No force push will be used.
echo.
set "CONFIRM="
set /p "CONFIRM=Commit and push to %EXPECTED_REMOTE%? Type Y to continue: "
if /i not "%CONFIRM%"=="Y" (
    echo Cancelled. No commit or push was made.
    goto :done
)

git -C "%WORKTREE%" diff --cached --quiet
if errorlevel 1 (
    git -C "%WORKTREE%" commit -m "Publish Nexus Planet legacy snapshot" -m "Organize the bot source, data, assets, dashboard, tests, and documentation. This repository is a historical snapshot, not the current production bot."
    if errorlevel 1 goto :failed
) else (
    echo No new staged changes to commit.
    goto :done
)

git -C "%WORKTREE%" push origin main
if errorlevel 1 (
    echo ERROR: Push failed. No force push was attempted.
    echo The temporary clone is retained for troubleshooting:
    echo %WORKTREE%
    goto :failed
)

echo.
echo Upload completed successfully.
goto :done

:blocked_secrets
echo ERROR: A .env file other than .env.example is tracked.
echo The temporary clone is retained for inspection:
echo %WORKTREE%
goto :failed

:blocked_runtime_data
echo ERROR: Runtime user records or a local database are tracked.
echo The temporary clone is retained for inspection:
echo %WORKTREE%
goto :failed

:failed
echo.
echo Upload stopped. The local project was not deleted; no force push was attempted.
pause
exit /b 1

:done
if defined WORKTREE if exist "%WORKTREE%\.git" rmdir /s /q "%WORKTREE%"
pause
exit /b 0
