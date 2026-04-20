#!/bin/bash
# 一键安装脚本（Mac/Linux）
set -e

echo "=============================="
echo " 小红书投流助手  安装程序"
echo "=============================="
echo ""

# 检查 Python
if ! command -v python3 &>/dev/null; then
  echo "❌ 未找到 python3，请先安装 Python 3.11+"
  exit 1
fi
PY_VER=$(python3 -c "import sys; print(sys.version_info.minor)")
echo "✓ Python 3.$PY_VER"

# 检查 Node
if ! command -v node &>/dev/null; then
  echo "❌ 未找到 Node.js，请先安装 Node.js 18+"
  exit 1
fi
echo "✓ Node $(node -v)"

# 检查 Ollama
if ! command -v ollama &>/dev/null; then
  echo "⚠ 未找到 Ollama，AI分析功能将不可用"
  echo "  安装：curl -fsSL https://ollama.com/install.sh | sh"
else
  echo "✓ Ollama $(ollama -v 2>/dev/null | head -1)"
fi

echo ""
echo "📦 安装 Python 依赖..."
cd backend
pip3 install -r requirements.txt --break-system-packages -q
playwright install chromium
playwright install-deps chromium
cd ..

echo ""
echo "📦 安装 Node 依赖..."
npm install
cd frontend && npm install && cd ..

echo ""
echo "⚙️  初始化配置..."
if [ ! -f backend/.env ]; then
  cp backend/.env.example backend/.env
  # 自动生成加密密钥
  KEY1=$(python3 -c "import secrets; print(secrets.token_hex(32))")
  KEY2=$(python3 -c "import secrets; print(secrets.token_hex(32))")
  sed -i '' "s/ENCRYPTION_KEY=.*/ENCRYPTION_KEY=$KEY1/" backend/.env 2>/dev/null || \
  sed -i "s/ENCRYPTION_KEY=.*/ENCRYPTION_KEY=$KEY1/" backend/.env
  sed -i '' "s/FIELD_ENCRYPTION_KEY=.*/FIELD_ENCRYPTION_KEY=$KEY2/" backend/.env 2>/dev/null || \
  sed -i "s/FIELD_ENCRYPTION_KEY=.*/FIELD_ENCRYPTION_KEY=$KEY2/" backend/.env
  echo "✓ 已创建 backend/.env，加密密钥自动生成"
  echo ""
  echo "⚠️  请编辑 backend/.env 填写数据库连接："
  echo "   POSTGRES_PASSWORD=你的数据库密码"
else
  echo "✓ backend/.env 已存在，跳过"
fi

echo ""
echo "=============================="
echo "✅ 安装完成！"
echo ""
echo "启动命令：npm run dev"
echo "=============================="
