"""Confere os achados do agente contra os defeitos plantados."""
import json
from pathlib import Path


def carregar(caminho: Path) -> dict:
    return json.loads(caminho.read_text(encoding="utf-8"))


def conferir(achados: list[dict], gabarito: dict) -> dict:
    """Cada achado cobre no máximo um defeito: mesmo arquivo, linha na tolerância."""
    tolerancia = gabarito["tolerancia_linhas"]
    encontrados, usados = [], set()
    for defeito in gabarito["defeitos"]:
        for i, achado in enumerate(achados):
            livre = i not in usados and achado["arquivo"] == defeito["arquivo"]
            if livre and abs(achado["linha"] - defeito["linha"]) <= tolerancia:
                encontrados.append(defeito["id"])
                usados.add(i)
                break
    todos = [d["id"] for d in gabarito["defeitos"]]
    return {
        "encontrados": encontrados,
        "perdidos": [d for d in todos if d not in encontrados],
        "extras": [a for i, a in enumerate(achados) if i not in usados],
    }
