from fastmcp import FastMCP

mcp = FastMCP("mesa-demo")


@mcp.tool
def consultar_catalogo(mesa: str) -> list[str]:
    """Devuelve las categorías de una mesa (datos de ejemplo)."""
    return ["Red y VPN", "Impresión y periféricos"] if mesa == "TI" else []


if __name__ == "__main__":
    mcp.run()
