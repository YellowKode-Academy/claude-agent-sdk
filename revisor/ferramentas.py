"""As ferramentas do revisor como funções puras. Nada aqui importa o SDK."""
import fnmatch
import re
from pathlib import Path

SEGREDOS = (".env", ".env.*", "*.pem", "*.key", "id_rsa*")
IGNORADOS = {".git", "__pycache__", ".venv", ".pytest_cache"}
LIMITE_LINHAS = 400
LIMITE_BUSCA = 50


class AcessoNegado(Exception):
    """O caminho pedido não pode ser lido pelo revisor."""


def eh_segredo(caminho: str | Path) -> bool:
    nome = Path(caminho).name
    return any(fnmatch.fnmatch(nome, padrao) for padrao in SEGREDOS)


def resolver(raiz: Path, caminho: str) -> Path:
    """Devolve o caminho absoluto, ou recusa se sair da raiz ou for segredo."""
    alvo = (raiz / caminho).resolve()
    if not alvo.is_relative_to(raiz.resolve()):
        raise AcessoNegado(f"{caminho}: fora do repositório em revisão")
    if eh_segredo(alvo):
        raise AcessoNegado(f"{caminho}: arquivo de segredo, leitura proibida")
    if not alvo.is_file():
        raise AcessoNegado(f"{caminho}: arquivo não existe")
    return alvo


def listar_arquivos(raiz: Path) -> list[str]:
    """Arquivos do repositório, sem pastas de cache e sem segredos."""
    arquivos = []
    for item in sorted(raiz.rglob("*")):
        relativo = item.relative_to(raiz)
        if item.is_file() and not set(relativo.parts) & IGNORADOS and not eh_segredo(item):
            arquivos.append(relativo.as_posix())
    return arquivos


def ler_arquivo(raiz: Path, caminho: str) -> str:
    """Conteúdo com número de linha, cortado em LIMITE_LINHAS."""
    linhas = resolver(raiz, caminho).read_text(encoding="utf-8").splitlines()
    texto = "\n".join(f"{n:4d}| {linha}" for n, linha in enumerate(linhas[:LIMITE_LINHAS], 1))
    if len(linhas) > LIMITE_LINHAS:
        texto += f"\n... ({len(linhas) - LIMITE_LINHAS} linhas cortadas)"
    return texto


def procurar(raiz: Path, padrao: str) -> list[str]:
    """Linhas dos arquivos .py que casam com a expressão regular."""
    regex = re.compile(padrao)
    achados = []
    for relativo in listar_arquivos(raiz):
        if not relativo.endswith(".py"):
            continue
        linhas = (raiz / relativo).read_text(encoding="utf-8").splitlines()
        for numero, linha in enumerate(linhas, 1):
            if regex.search(linha):
                achados.append(f"{relativo}:{numero}: {linha.strip()}")
    return achados[:LIMITE_BUSCA]
