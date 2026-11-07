# 通过标准 MCP 客户端（stdio）调用 eda-agent 的原生工具，便于在未加载 MCP 的会话中按工具语义操作 AD。
# 用法：python mcpcall.py <调用列表.json>
#   调用列表格式：[["工具名", {参数}], ...]，按顺序执行，任一调用报错即停止。
#   python mcpcall.py --list   列出全部工具名
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

服务 = StdioServerParameters(
    command=sys.executable, args=["-m", "eda_agent"], env={"EDA_AGENT_BACKEND": "altium", "PYTHONIOENCODING": "utf-8"})


async def main() -> None:
    async with stdio_client(服务) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            if sys.argv[1] == "--list":
                工具 = await s.list_tools()
                print("\n".join(sorted(t.name for t in 工具.tools)))
                return
            调用 = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
            for 名, 参数 in 调用:
                结果 = await s.call_tool(名, 参数)
                文本 = "\n".join(c.text for c in 结果.content if hasattr(c, "text"))
                print(f"=== {名} {'失败' if 结果.isError else '成功'}\n{文本}")
                if 结果.isError:
                    sys.exit(1)


asyncio.run(main())
