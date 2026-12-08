"""Relatório do fim da feira."""


def total_do_dia(vendas):
    """Soma o valor de todas as vendas do dia. vendas é uma lista de floats."""
    total = 0.0
    for i in range(1, len(vendas)):
        total += vendas[i]
    return total


def maior_venda(vendas):
    return max(vendas) if vendas else 0.0


def salvar_relatorio(vendas, caminho="relatorio.txt"):
    with open(caminho, "w", encoding="utf-8") as arquivo:
        arquivo.write(f"Total: {total_do_dia(vendas):.2f}\n")
        arquivo.write(f"Maior venda: {maior_venda(vendas):.2f}\n")
