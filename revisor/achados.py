"""O relatório da revisão: o único lugar onde o agente "escreve"."""
from dataclasses import asdict, dataclass
from pathlib import Path

from .ferramentas import resolver

CATEGORIAS = ("bug", "seguranca", "manutencao", "teste")
GRAVIDADES = ("alta", "media", "baixa")


@dataclass(frozen=True)
class Achado:
    arquivo: str
    linha: int
    categoria: str
    gravidade: str
    descricao: str


class Relatorio:
    def __init__(self, raiz: Path):
        self.raiz = raiz
        self.achados: list[Achado] = []

    def registrar(self, arquivo, linha, categoria, gravidade, descricao) -> Achado:
        """Valida tudo antes de guardar; erro vira ValueError com o motivo."""
        if categoria not in CATEGORIAS:
            raise ValueError(f"categoria '{categoria}' inválida; use {CATEGORIAS}")
        if gravidade not in GRAVIDADES:
            raise ValueError(f"gravidade '{gravidade}' inválida; use {GRAVIDADES}")
        total = len(resolver(self.raiz, arquivo).read_text(encoding="utf-8").splitlines())
        if not 1 <= int(linha) <= total:
            raise ValueError(f"{arquivo} tem {total} linhas; a linha {linha} não existe")
        if not str(descricao).strip():
            raise ValueError("descrição vazia")
        if any(a.arquivo == arquivo and a.linha == int(linha) for a in self.achados):
            raise ValueError(f"já existe achado em {arquivo}:{linha}")
        achado = Achado(arquivo, int(linha), categoria, gravidade, str(descricao).strip())
        self.achados.append(achado)
        return achado

    def como_dicts(self) -> list[dict]:
        return [asdict(a) for a in self.achados]
