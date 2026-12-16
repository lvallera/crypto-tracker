"""Gestão de alertas de variação de preço."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

PASTA_DADOS = Path(__file__).resolve().parent / "data"
FICHEIRO_ALERTAS = PASTA_DADOS / "alertas.json"

_REGRAS_VAZIAS: Dict[str, Any] = {"alertas": []}


def _normalizar_id(moeda: str) -> str:
    """Normaliza o nome de uma moeda para usar como chave."""
    return "".join(caracter for caracter in str(moeda).lower().strip() if caracter.isalnum() or caracter in "._-")


def carregar() -> Dict[str, Any]:
    """Carrega as regras de alerta a partir do ficheiro JSON."""
    if FICHEIRO_ALERTAS.exists():
        try:
            with FICHEIRO_ALERTAS.open("r", encoding="utf-8") as ficheiro:
                dados = json.load(ficheiro)
            if isinstance(dados, dict) and isinstance(dados.get("alertas"), list):
                return dados
        except (json.JSONDecodeError, OSError):
            pass
    return {"alertas": []}


def guardar(regras: Dict[str, Any]) -> None:
    """Guarda as regras de alerta em ficheiro JSON."""
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    with FICHEIRO_ALERTAS.open("w", encoding="utf-8") as ficheiro:
        json.dump(regras, ficheiro, indent=2, ensure_ascii=False)
        ficheiro.write("\n")


def adicionar(moeda: str, variacao_pct: float) -> Dict[str, Any]:
    """Adiciona (ou substitui) uma regra de alerta para uma moeda."""
    if variacao_pct == 0:
        raise ValueError("A variação não pode ser zero.")
    chave = _normalizar_id(moeda)
    regras = carregar()
    regras["alertas"] = [regra for regra in regras["alertas"] if _normalizar_id(regra.get("moeda", "")) != chave]
    regras["alertas"].append({"moeda": chave, "variacao_pct": float(variacao_pct)})
    guardar(regras)
    return regras


def remover(moeda: str) -> Dict[str, Any]:
    """Remove a regra de alerta de uma moeda. Devolve False se não existia."""
    chave = _normalizar_id(moeda)
    regras = carregar()
    before = len(regras["alertas"])
    regras["alertas"] = [regra for regra in regras["alertas"] if _normalizar_id(regra.get("moeda", "")) != chave]
    guardar(regras)
    return len(regras["alertas"]) < before


def listar(regras: Dict[str, Any] | None = None) -> List[Dict[str, Any]]:
    """Devolve a lista de regras (a recebida ou a carregada)."""
    if regras is None:
        regras = carregar()
    return regras.get("alertas", [])