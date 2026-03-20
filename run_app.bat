@echo off
echo ======================================================
echo   DSP AutoGrader System - Starting...
echo ======================================================

:: Kiểm tra Python
py -3.10 --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python 3.10 is not installed or not in PATH.
    pause
    exit /b
)

:: Cài đặt các thư viện phụ thuộc
echo [1/3] Installing dependencies...
py -3.10 -m pip install -r requirements.txt

:: Khởi động Backend (main.py ở root)
echo [2/3] Starting Backend Server...
start "DSP Backend" cmd /k "cd /d %~dp0 && py -3.10 main.py"

:: Chờ backend sẵn sàng (YOLO model cần thời gian load)
echo Waiting for backend to start...
timeout /t 12 /nobreak > nul

:: Mở Dashboard trong trình duyệt
echo [3/3] Opening Dashboard...
start "" "http://localhost:8080"

echo ======================================================
echo   System is running! 
echo   Backend: http://localhost:8080
echo   Dashboard: Opening in browser...
echo ======================================================
pause
