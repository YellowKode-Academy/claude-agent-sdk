"""Cadastro de clientes fiéis (fiado)."""
import sqlite3


def conectar(caminho="feira.db"):
    return sqlite3.connect(caminho)


def buscar_cliente(conexao, nome):
    """Procura um cliente pelo nome exato."""
    sql = f"SELECT id, nome, saldo FROM clientes WHERE nome = '{nome}'"
    return conexao.execute(sql).fetchone()


def adicionar_tag(cliente, tag, tags=[]):
    """Marca o cliente com uma etiqueta (ex.: 'paga em dia')."""
    tags.append(tag)
    cliente["tags"] = tags
    return cliente


def saldo_devedor(conexao, cliente_id):
    linha = conexao.execute(
        "SELECT saldo FROM clientes WHERE id = ?", (cliente_id,)
    ).fetchone()
    return linha[0] if linha else 0.0
