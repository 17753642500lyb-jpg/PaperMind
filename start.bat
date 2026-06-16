@echo off
chcp 65001 >nul
title PaperMind 启动器

echo ========================================
echo   PaperMind 智能文档索引工具
echo ========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

REM 检查 Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Node.js，请先安装 Node.js 18+
    pause
    exit /b 1
)

REM 检查依赖
echo [1/3] 检查后端依赖...
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo      安装后端依赖...
    pip install -r requirements.txt -r webapp/requirements.txt -q
)

echo [2/3] 检查前端依赖...
if not exist "papermind-frontend\node_modules" (
    echo      安装前端依赖...
    cd papermind-frontend && npm install --silent && cd ..
)

echo [3/3] 启动服务...
echo.
echo ========================================
echo   后端: http://localhost:8000
echo   前端: http://localhost:3000
echo   按 Ctrl+C 停止服务
echo ========================================
echo.

REM 启动后端（新窗口）
start "PaperMind 后端" cmd /k "cd webapp && uvicorn main:app --reload --port 8000"

REM 等待后端启动
timeout /t 2 /nobreak >nul

REM 启动前端（新窗口）
start "PaperMind 前端" cmd /k "cd papermind-frontend && npm run dev"

echo 服务已启动！
echo.
echo 关闭此窗口不会停止服务，需手动关闭后端和前端窗口。
echo.
pause