"""As ferramentas do revisor embrulhadas como servidor MCP dentro do processo."""
import re
from pathlib import Path

from claude_agent_sdk import ToolAnnotations, create_sdk_mcp_server, tool

from .achados import CATEGORIAS, GRAVIDADES, Relatorio
from .ferramentas import AcessoNegado, ler_arquivo, listar_arquivos, procurar

SO_LEITURA = ToolAnnotations(readOnlyHint=True)


def responder(funcao, *argumentos) -> dict:
    """Chama a função pura; erro conhecido vira resultado com is_error."""
    try:
        saida = funcao(*argumentos)
    except (AcessoNegado, ValueError, TypeError, re.error) as erro:
        return {"content": [{"type": "text", "text": f"Erro: {erro}"}], "is_error": True}
    if isinstance(saida, list):
        saida = "\n".join(saida) or "(nada encontrado)"
    return {"content": [{"type": "text", "text": str(saida)}]}


def ferramenta_listar(raiz: Path):
    @tool("listar_arquivos", "Lista os arquivos do repositório em revisão.", {}, annotations=SO_LEITURA)
    async def listar(args):
        return responder(listar_arquivos, raiz)
    return listar


def ferramenta_ler(raiz: Path):
    @tool("ler_arquivo", "Lê um arquivo do repositório, com número de linha.",
          {"caminho": str}, annotations=SO_LEITURA)
    async def ler(args):
        return responder(ler_arquivo, raiz, args["caminho"])
    return ler


def ferramenta_procurar(raiz: Path):
    @tool("procurar", "Procura uma expressão regular nos arquivos .py.",
          {"padrao": str}, annotations=SO_LEITURA)
    async def buscar(args):
        return responder(procurar, raiz, args["padrao"])
    return buscar


ESQUEMA_ACHADO = {
    "type": "object",
    "properties": {
        "arquivo": {"type": "string", "description": "caminho relativo, ex.: caixa/precos.py"},
        "linha": {"type": "integer", "minimum": 1},
        "categoria": {"type": "string", "enum": list(CATEGORIAS)},
        "gravidade": {"type": "string", "enum": list(GRAVIDADES)},
        "descricao": {"type": "string", "description": "o defeito e a correção sugerida"},
    },
    "required": ["arquivo", "linha", "categoria", "gravidade", "descricao"],
}


def ferramenta_registrar(relatorio: Relatorio):
    @tool("registrar_achado", "Registra um defeito encontrado na revisão.", ESQUEMA_ACHADO)
    async def registrar(args):
        campos = [args.get(c) for c in ESQUEMA_ACHADO["required"]]
        return responder(lambda: f"Registrado: {relatorio.registrar(*campos)}")
    return registrar


def criar_servidor(raiz: Path, relatorio: Relatorio):
    """Um servidor MCP que roda no mesmo processo do seu programa."""
    ferramentas = [ferramenta_listar(raiz), ferramenta_ler(raiz),
                   ferramenta_procurar(raiz), ferramenta_registrar(relatorio)]
    return create_sdk_mcp_server(name="revisor", version="1.0.0", tools=ferramentas)
