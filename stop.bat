@echo off
chcp 65001 >nul
title PaperMind 停止器

echo 正在停止 PaperMind 服务...

REM 停止后端（uvicorn）
taskkill /fi "WINDOWTITLE eq PaperMind 后端*" /f >nul 2>&1
taskkill /fi "IMAGENAME eq python.exe" /f >nul 2>&1

REM 停止前端（node）
taskkill /fi "WINDOWTITLE eq PaperMind 前端*" /f >nul 2>&1

echo 服务已停止。
timeout /t 2 /nobreak >nul