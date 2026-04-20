@echo off
chcp 65001 > nul
echo ==============================
echo  小红书投流助手  安装程序 (Windows)
echo ==============================

where python >nul 2>&1
if errorlevel 1 (echo ❌ 未找到 Python & pause & exit /b 1)
echo ✓ Python OK

where node >nul 2>&1
if errorlevel 1 (echo ❌ 未找到 Node.js & pause & exit /b 1)
echo ✓ Node OK

echo.
echo 📦 安装 Python 依赖...
cd backend
pip install -r requirements.txt -q
playwright install chromium
cd ..

echo.
echo 📦 安装 Node 依赖...
npm install
cd frontend && npm install && cd ..

echo.
if not exist backend\.env (
  copy backend\.env.example backend\.env
  echo ✓ 已创建 backend\.env
  echo ⚠️  请编辑 backend\.env 填写数据库密码
) else (
  echo ✓ backend\.env 已存在
)

echo.
echo ==============================
echo ✅ 安装完成！
echo 启动命令：npm run dev
echo ==============================
pause
