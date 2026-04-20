# 小红书投流助手 · 本地桌面版

## 快速开始

### 1. 安装（首次）
```bash
# Mac/Linux
bash scripts/setup.sh

# Windows
scripts\setup.bat
```

### 2. 配置数据库
编辑 `backend/.env`，填入云端 PostgreSQL 连接信息：
```
POSTGRES_PASSWORD=你的数据库密码
POSTGRES_HOST=你的云服务器IP
```

### 3. 启动
```bash
npm run dev
```
Electron 窗口会自动打开，后端自动启动在 localhost:8000。

### 4. 本地 AI（首次需要下载模型）
```bash
ollama pull gemma4   # 约 8-12GB，只需下载一次
```

---

## 项目结构
```
xhs-electron/
├── electron/
│   ├── main.js      # Electron 主进程
│   └── preload.js   # 安全桥接
├── backend/         # Python FastAPI 后端
│   ├── api/         # 接口路由
│   ├── crawler/
│   │   ├── juguang.py   # 聚光爬虫
│   │   └── qianfan.py   # 千帆爬虫
│   ├── ai/
│   │   ├── prompts.py       # 7种专属Prompt
│   │   └── local_client.py  # Ollama调用
│   └── main.py
├── frontend/        # React 前端
│   └── src/
├── scripts/         # 安装脚本
└── package.json
```

## 平台说明
| 平台 | 适用客户 | 爬虫文件 |
|---|---|---|
| 小红书聚光 | 客资、种草 | crawler/juguang.py |
| 小红书千帆 | 商消 | crawler/qianfan.py |

## 数据安全
- 所有客户数据（名称、余额、ROI、开口成本等）AES-256 加密后存云端
- 账户密码独立加密密钥
- 截图存本地，不上传
- Ollama AI 本地运行，不联网

## 常见问题
**Q: 爬虫登录失败？**
A: 平台可能需要验证码，运行时先设 `headless=False` 手动完成验证，之后 Cookie 自动缓存。

**Q: AI 分析很慢？**
A: Gemma 4 CPU 模式每次分析约 1-3 分钟，属正常。

**Q: 如何切换平台？**
A: 账户配置里选平台（聚光/千帆），爬虫自动切换。
