"""Gestão da carteira de criptomoedas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

PASTA_DADOS = Path(__file__).resolve().parent / "data"
FICHEIRO_CARTEIRA = PASTA_DADOS / "carteira.json"


def _normalizar_id(moeda: str) -> str:
    """Normaliza o nome de uma moeda para usar como chave."""
    return "".join(caracter for caracter in str(moeda).lower().strip() if caracter.isalnum() or caracter in "._-")


def _limpar_quantidade(quantidade: float) -> float:
    """Remove ruído de vírgula flutuante (ex.: 0.05 + 0.1 = 0.15000000002)."""
    return round(quantidade, 12)


def carregar() -> Dict[str, Any]:
    """Carrega a carteira a partir do ficheiro JSON."""
    if FICHEIRO_CARTEIRA.exists():
        try:
            with FICHEIRO_CARTEIRA.open("r", encoding="utf-8") as ficheiro:
                dados = json.load(ficheiro)
            if isinstance(dados, dict) and isinstance(dados.get("holdings"), dict):
                return dados
        except (json.JSONDecodeError, OSError):
            pass
    return {"holdings": {}}


def guardar(carteira: Dict[str, Any]) -> None:
    """Guarda a carteira em ficheiro JSON."""
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    with FICHEIRO_CARTEIRA.open("w", encoding="utf-8") as ficheiro:
        json.dump(carteira, ficheiro, indent=2, ensure_ascii=False)
        ficheiro.write("\n")


def adicionar(moeda: str, quantidade: float) -> Dict[str, Any]:
    """Adiciona (ou aumenta) uma posição à carteira."""
    if quantidade <= 0:
        raise ValueError("A quantidade deve ser superior a zero.")
    chave = _normalizar_id(moeda)
    carteira = carregar()
    if chave in carteira["holdings"]:
        carteira["holdings"][chave]["quantidade"] = _limpar_quantidade(
            carteira["holdings"][chave]["quantidade"] + quantidade
        )
    else:
        carteira["holdings"][chave] = {"quantidade": _limpar_quantidade(quantidade)}
    guardar(carteira)
    return carteira


def remover(moeda: str, quantidade: float | None = None) -> Dict[str, Any]:
    """Remove uma posição (ou parte dela) da carteira."""
    chave = _normalizar_id(moeda)
    carteira = carregar()
    if chave not in carteira["holdings"]:
        raise ValueError(f"A carteira não tem nenhuma posição em '{moeda}'.")
    if quantidade is None:
        del carteira["holdings"][chave]
    else:
        quantidade_actual = carteira["holdings"][chave].get("quantidade", 0)
        if quantidade < 0 or quantidade > quantidade_actual:
            raise ValueError(f"Quantidade a remover inválida (disponível: {quantidade_actual}).")
        restante = _limpar_quantidade(quantidade_actual - quantidade)
        if restante == 0:
            del carteira["holdings"][chave]
        else:
            carteira["holdings"][chave]["quantidade"] = restante
    guardar(carteira)
    return carteira


def listar(carteira: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Devolve a carteira carregada (ou a recebida)."""
    return carteira if carteira is not None else carregar()


def total(carteira: Dict[str, Any], precos: Dict[str, Any], moeda_base: str = "usd") -> Dict[str, Any]:
    """Calcula o valor total da carteira e o valor por posição."""
    holdings = carteira.get("holdings", {}) if isinstance(carteira, dict) else {}
    valores = {}
    total = 0.0
    for moeda_id, dados in holdings.items():
        quantidade = _limpar_quantidade(float(dados.get("quantidade", 0) or 0))
        info_preco = precos.get(moeda_id, {}).get(moeda_base) if isinstance(precos, dict) else None
        if info_preco is None:
            continue
        valor = quantidade * float(info_preco)
        valores[moeda_id] = {"quantidade": quantidade, "moeda": moeda_base.upper(), "preco": float(info_preco), "valor": valor}
        total += valor
    return {"total": total, "valores": valores, "moeda_base": moeda_base.upper()}