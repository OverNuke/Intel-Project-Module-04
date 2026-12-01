import asyncio
from pathlib import Path

from langchain.mcp import MCPAdapter


async def main():
    async with MCPAdapter(Path("servidor_mcp.py")) as adaptador:
        herramientas = await adaptador.list_tools()
    print("herramientas:", [h.name for h in herramientas])
    print("respuesta:", await herramientas[0].ainvoke({"mesa": "TI"}))


asyncio.run(main())
