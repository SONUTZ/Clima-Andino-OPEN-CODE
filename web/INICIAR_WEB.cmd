@echo off
cd /d "%~dp0"
if exist "out\index.html" (
  echo Clima Andino: http://127.0.0.1:8515
  node scripts/serve.mjs
) else (
  echo Primero ejecuta npm ci y npm run build desde esta carpeta.
)
pause
