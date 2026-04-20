"""
本地AI客户端（运行在你的本地机器上）
功能：轮询云端待处理分析任务 → 调用本地Ollama Gemma4 → 回传结果到云端

使用方式：
    python -m backend.ai.local_client --server https://你的云服务器地址

依赖：pip install httpx ollama
"""
import asyncio
import argparse
import logging
import httpx
import ollama

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("ai-client")

POLL_INTERVAL = 10  # 秒
MODEL = "gemma4"


async def poll_and_process(server_url: str, api_key: str = None):
    """持续轮询云端，处理待分析任务"""
    headers = {}
    if api_key:
        headers["X-API-Key"] = api_key

    async with httpx.AsyncClient(base_url=server_url, headers=headers, timeout=60) as client:
        log.info(f"AI客户端启动，连接云端：{server_url}")
        log.info(f"使用模型：{MODEL}")

        while True:
            try:
                # 1. 拉取待处理任务
                resp = await client.get("/api/analysis/pending")
                resp.raise_for_status()
                tasks = resp.json()

                if not tasks:
                    await asyncio.sleep(POLL_INTERVAL)
                    continue

                log.info(f"获取到 {len(tasks)} 个待处理任务")

                for task in tasks:
                    analysis_id = task["analysis_id"]
                    analysis_type = task["analysis_type"]
                    prompt = task["prompt"]

                    log.info(f"开始处理任务 {analysis_id}（{analysis_type}）")

                    try:
                        # 2. 调用本地 Ollama
                        result_text = await run_ollama(prompt)

                        # 3. 回传结果
                        await client.post("/api/analysis/submit", json={
                            "analysis_id": analysis_id,
                            "result": result_text,
                            "model_used": MODEL,
                        })
                        log.info(f"任务 {analysis_id} 完成，已回传结果")

                    except Exception as e:
                        log.error(f"任务 {analysis_id} 处理失败: {e}")
                        # 标记失败，不阻塞后续任务
                        try:
                            await client.post("/api/analysis/submit", json={
                                "analysis_id": analysis_id,
                                "result": f"分析失败：{str(e)}",
                                "model_used": MODEL,
                            })
                        except Exception:
                            pass

            except httpx.ConnectError:
                log.warning("无法连接云端，等待重试...")
            except Exception as e:
                log.error(f"轮询异常: {e}")

            await asyncio.sleep(POLL_INTERVAL)


async def run_ollama(prompt: str) -> str:
    """调用本地 Ollama Gemma4"""
    loop = asyncio.get_event_loop()

    def _call():
        client = ollama.Client()
        response = client.chat(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是一名专业的小红书投流优化师，擅长数据分析和投放策略优化。"
                        "请用中文回答，输出结构化Markdown格式，要具体可操作。"
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            options={"temperature": 0.3, "num_predict": 2000},
        )
        return response["message"]["content"]

    result = await loop.run_in_executor(None, _call)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="小红书投流助手 - 本地AI客户端")
    parser.add_argument("--server", required=True, help="云端服务器地址，如 https://example.com")
    parser.add_argument("--api-key", default=None, help="API密钥（可选）")
    args = parser.parse_args()

    asyncio.run(poll_and_process(args.server, args.api_key))
