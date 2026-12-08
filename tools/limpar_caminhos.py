"""Troca caminhos do computador de quem rodou a bancada por marcadores neutros.

Uso: python tools/limpar_caminhos.py
Roda depois da bancada e antes de qualquer publicação. Não muda números.
"""
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def variantes(caminho: Path) -> list[str]:
    texto = str(caminho)
    return [json.dumps(texto)[1:-1], texto, caminho.as_posix()]


def limpar(texto: str) -> str:
    for marcador, caminho in (("<companion>", RAIZ), ("<home>", Path.home())):
        for forma in variantes(caminho):
            texto = texto.replace(forma, marcador)
    return re.sub(r"[A-Za-z]:\\\\Users\\\\[^\\\"]+", "<home>", texto)


def main() -> None:
    for arquivo in sorted((RAIZ / "bancada").glob("*.json")):
        antes = arquivo.read_text(encoding="utf-8")
        depois = limpar(antes)
        if depois != antes:
            arquivo.write_text(depois, encoding="utf-8")
            print("limpo:", arquivo.name)


if __name__ == "__main__":
    main()
