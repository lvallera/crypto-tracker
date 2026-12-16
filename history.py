"""Persistência do histórico de snapshots da carteira em SQLite."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

PASTA_DADOS = Path(__file__).resolve().parent / "data"
FICHEIRO_BD = PASTA_DADOS / "historico.db"

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data_hora TEXT NOT NULL,
    total REAL NOT NULL,
    moeda_base TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS itens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_id INTEGER NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    moeda TEXT NOT NULL,
    preco REAL NOT NULL,
    quantidade REAL NOT NULL,
    valor REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_itens_snapshot ON itens(snapshot_id);
"""


def _ligar() -> sqlite3.Connection:
    """Abre (criando se necessário) a base de dados e garante o esquema."""
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    ligacao = sqlite3.connect(FICHEIRO_BD)
    ligacao.row_factory = sqlite3.Row
    ligacao.executescript(_ESQUEMA)
    return ligacao


def registar_snapshot(carteira: Dict[str, Any], precos: Dict[str, Any], moeda_base: str = "usd") -> int:
    """Guarda um snapshot dos preços atuais e devolve o id do registo."""
    holdings = carteira.get("holdings", {}) if isinstance(carteira, dict) else {}
    if not holdings:
        raise ValueError("A carteira está vazia; nada para registar.")

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total = 0.0
    linhas: List[tuple] = []
    for moeda_id, dados in holdings.items():
        quantidade = float(dados.get("quantidade", 0) or 0)
        info = precos.get(moeda_id, {}) if isinstance(precos, dict) else {}
        preco = float(info.get(moeda_base, 0) or 0)
        valor = quantidade * preco
        if valor <= 0:
            continue
        linhas.append((moeda_id, preco, quantidade, valor))
        total += valor

    if not linhas:
        raise ValueError("Sem preços válidos para registar.")

    with _ligar() as ligacao:
        cursor = ligacao.execute(
            "INSERT INTO snapshots (data_hora, total, moeda_base) VALUES (?, ?, ?)",
            (agora, total, moeda_base.upper()),
        )
        snapshot_id = cursor.lastrowid
        ligacao.executemany(
            "INSERT INTO itens (snapshot_id, moeda, preco, quantidade, valor) VALUES (?, ?, ?, ?, ?)",
            [(snapshot_id, linha[0], linha[1], linha[2], linha[3]) for linha in linhas],
        )
    return snapshot_id


def listar_snapshots(limite: int = 30) -> List[Dict[str, Any]]:
    """Devolve os snapshots registados, do mais recente para o mais antigo."""
    with _ligar() as ligacao:
        rows = ligacao.execute(
            "SELECT id, data_hora, total, moeda_base FROM snapshots ORDER BY id DESC LIMIT ?",
            (limite,),
        ).fetchall()
    return [
        {"id": row["id"], "data_hora": row["data_hora"], "total": row["total"], "moeda_base": row["moeda_base"]}
        for row in rows
    ]


def snapshot_detalhe(snapshot_id: int) -> Dict[str, Any]:
    """Devolve o snapshot com as posições individuais."""
    with _ligar() as ligacao:
        cabecalho = ligacao.execute(
            "SELECT id, data_hora, total, moeda_base FROM snapshots WHERE id = ?", (snapshot_id,)
        ).fetchone()
        if cabecalho is None:
            raise ValueError(f"Snapshot {snapshot_id} não encontrado.")
        itens = ligacao.execute(
            "SELECT moeda, preco, quantidade, valor FROM itens WHERE snapshot_id = ? ORDER BY moeda",
            (snapshot_id,),
        ).fetchall()
    return {
        "id": cabecalho["id"],
        "data_hora": cabecalho["data_hora"],
        "total": cabecalho["total"],
        "moeda_base": cabecalho["moeda_base"],
        "posicoes": [dict(row) for row in itens],
    }


def evolucao_total(moeda_base: str = "usd") -> List[Dict[str, Any]]:
    """Devolve a evolução do valor total registado ao longo do tempo."""
    with _ligar() as ligacao:
        rows = ligacao.execute(
            "SELECT data_hora, total FROM snapshots WHERE UPPER(moeda_base) = ? ORDER BY id",
            (moeda_base.upper(),),
        ).fetchall()
    return [{"data_hora": row["data_hora"], "total": row["total"]} for row in rows]


def evolucao_por_moeda(moeda: str, moeda_base: str = "usd") -> List[Dict[str, Any]]:
    """Devolve a evolução de uma posição (preço e quantidade) ao longo do tempo."""
    chave = "".join(c for c in str(moeda).lower().strip() if c.isalnum() or c in "._-")
    with _ligar() as ligacao:
        rows = ligacao.execute(
            """SELECT s.data_hora, i.preco, i.quantidade, i.valor
               FROM itens i JOIN snapshots s ON s.id = i.snapshot_id
               WHERE i.moeda = ? AND UPPER(s.moeda_base) = ?
               ORDER BY s.id""",
            (chave, moeda_base.upper()),
        ).fetchall()
    return [
        {"data_hora": row["data_hora"], "preco": row["preco"], "quantidade": row["quantidade"], "valor": row["valor"]}
        for row in rows
    ]


def ultimo_preco_registado(moeda: str, moeda_base: str = "usd") -> float | None:
    """Devolve o último preço registado para uma moeda, ou None se não existir."""
    chave = "".join(c for c in str(moeda).lower().strip() if c.isalnum() or c in "._-")
    with _ligar() as ligacao:
        row = ligacao.execute(
            """SELECT i.preco FROM itens i
               JOIN snapshots s ON s.id = i.snapshot_id
               WHERE i.moeda = ? AND UPPER(s.moeda_base) = ?
               ORDER BY s.id DESC LIMIT 1""",
            (chave, moeda_base.upper()),
        ).fetchone()
    return float(row["preco"]) if row else None