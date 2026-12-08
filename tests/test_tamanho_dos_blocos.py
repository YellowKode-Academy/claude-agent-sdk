"""Regra do livro: todo bloco de código mostrado cabe em 25 linhas.

Confere cada função e classe pequena dos arquivos que o livro cita.
"""
import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVOS = sorted(RAIZ.glob("revisor/*.py")) + [RAIZ / "tests" / "cli_falso.py"]


def funcoes(caminho: Path):
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    for no in ast.walk(arvore):
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            inicio = min([d.lineno for d in no.decorator_list] + [no.lineno])
            yield no.name, no.end_lineno - inicio + 1


@pytest.mark.parametrize("caminho", ARQUIVOS, ids=lambda p: p.name)
def test_toda_funcao_cabe_em_25_linhas(caminho):
    grandes = [(nome, n) for nome, n in funcoes(caminho) if n > 25]
    assert grandes == []
