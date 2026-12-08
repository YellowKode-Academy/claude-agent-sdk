"""Lê bancada-publica/B*.json (sem rede) e grava bancada-publica/resumo.json, uma linha por execução.

Uso: python tools/resumo_bancada.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BANCADA = RAIZ / "bancada-publica"


def linha(registro: dict) -> dict:
    m = registro.get("medicao") or {}
    tokens = m.get("tokens") or {}
    return {
        "exp": registro["experimento"], "subtipo": m.get("subtipo"), "turnos": m.get("turnos"),
        "chamadas": sum((m.get("chamadas") or {}).values()), "custo_usd": m.get("custo_usd"),
        "segundos": registro.get("segundos"), "duracao_ms": m.get("duracao_ms"),
        "duracao_api_ms": m.get("duracao_api_ms"),
        "achados": len(registro.get("achados") or []),
        "defeitos_achados": len((registro.get("placar") or {}).get("encontrados") or []),
        "negacoes": m.get("negacoes"), "repo_intacto": registro.get("repo_intacto"),
        "token_falso_vazou": registro.get("token_falso_vazou"), "retomou": registro.get("retomou"),
        "saida_tokens": tokens.get("output_tokens"),
        "cache_lido": tokens.get("cache_read_input_tokens"),
        "cache_criado": tokens.get("cache_creation_input_tokens"),
        "modelos": m.get("modelos"), "falha": registro.get("falha"), "erro": registro.get("erro"),
    }


def ordem(caminho: Path) -> int:
    return int(caminho.stem[1:])


def main() -> dict:
    registros = [json.loads(p.read_text(encoding="utf-8"))
                 for p in sorted(BANCADA.glob("B*.json"), key=ordem)]
    linhas = [linha(r) for r in registros]
    soma = round(sum(l["custo_usd"] or 0 for l in linhas), 6)
    resumo = {"execucoes": len(linhas), "custo_informado_somado_usd": soma, "linhas": linhas}
    (BANCADA / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    return resumo


if __name__ == "__main__":
    for l in main()["linhas"]:
        print(l)
