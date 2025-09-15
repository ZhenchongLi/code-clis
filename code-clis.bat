@echo off
REM Code CLI Tools - Windows entry point

REM Check Python version
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" 2>nul
if errorlevel 1 (
    echo Error: Python 3.11 or higher is required
    exit /b 1
)

REM Change to script directory
cd /d "%~dp0"

REM Add src to Python path and run
python -c "import sys; sys.path.insert(0, 'src'); from code_clis.main import main; main()" %*