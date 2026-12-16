"""Cliente da API da CoinGecko com rate limiting."""

from __future__ import annotations

import json
import os
import time
import urllib.parse
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Union

import requests

PASTA_RAIZ = Path(__file__).resolve().parent
FICHEIRO_CONFIG = PASTA_RAIZ / "config.json"
FICHEIRO_CONFIG_EXEMPLO = PASTA_RAIZ / "config.example.json"

CONFIG_PADRAO: Dict[str, Any] = {
    "base_url": "https://api.coingecko.com/api/v3",
    "api_key": "",
    "rate_limit": {"min_interval_seconds": 2.5},
    "moeda_base": "usd",
}


def _carregar_config() -> Dict[str, Any]:
    """Carrega a configuração, usando valores padrão em falta."""
    config = dict(CONFIG_PADRAO)
    if FICHEIRO_CONFIG.exists():
        try:
            with FICHEIRO_CONFIG.open("r", encoding="utf-8") as ficheiro:
                config.update(json.load(ficheiro))
        except (json.JSONDecodeError, OSError):
            pass
    return config


_CONFIG = _carregar_config()
_BASE_URL = str(_CONFIG.get("base_url", "https://api.coingecko.com/api/v3")).rstrip("/")
_API_KEY = str(_CONFIG.get("api_key", "")).strip()
_MIN_INTERVALO = float(_CONFIG.get("rate_limit", {}).get("min_interval_seconds", 2.5))
_MOEDA_BASE = str(_CONFIG.get("moeda_base", "usd")).lower()
MOEDA_BASE = _MOEDA_BASE  # exposição pública da moeda de referência

_ultimo_pedido_em_segundos = 0.0


def _esperar_rate_limit() -> None:
    """Impede pedidos mais rápidos do que o intervalo mínimo definido."""
    global _ultimo_pedido_em_segundos
    agora = time.monotonic()
    decorrido = agora - _ultimo_pedido_em_segundos
    if _ultimo_pedido_em_segundos > 0 and decorrido < _MIN_INTERVALO:
        time.sleep(_MIN_INTERVALO - decorrido)
    _ultimo_pedido_em_segundos = time.monotonic()


def _pedido(caminho: str, params: Union[Dict[str, Any], None] = None) -> Any:
    """Faz um pedido à API com rate limiting e gestão de erros."""
    _esperar_rate_limit()
    url = f"{_BASE_URL}/{caminho.lstrip('/')}"
    headers = {"Accept": "application/json"}
    if _API_KEY:
        headers["x-cg-demo-api-key"] = _API_KEY

    try:
        resposta = requests.get(url, params=params, headers=headers, timeout=10)
    except requests.RequestException as exc:
        raise RuntimeError(f"Erro de ligação à API: {exc}") from exc

    if resposta.status_code == 429:
        raise RuntimeError("Rate limit atingido. Tente novamente em alguns segundos.")
    if resposta.status_code != 200:
        raise RuntimeError(f"API devolveu erro {resposta.status_code}: {resposta.text}")

    try:
        return resposta.json()
    except ValueError as exc:
        raise RuntimeError("A API devolveu uma resposta não-JSON.") from exc


def _identificador(texto: str) -> str:
    """Normaliza um texto para usar como id de moeda."""
    return "".join(caracter for caracter in texto.lower().strip() if caracter.isalnum() or caracter in "._-")


def _obter_ids_moeda(ids: Union[str, List[str]]) -> List[str]:
    """Converte nomes de moedas em ids válidos da API."""
    if isinstance(ids, str):
        ids = [ids]
    ids_normalizados = [_identificador(id) for id in ids if str(id).strip()]
    if not ids_normalizados:
        raise ValueError("Nenhum id de moeda fornecido.")
    return ids_normalizados


def lista_moedas() -> List[Dict[str, Any]]:
    """Devolve a lista de moedas suportadas na API."""
    return _pedido("/asset_lists", {"per_page": 250}) or []


def precos(ids: Union[str, List[str]], vs_moeda: Union[str, None] = None) -> Dict[str, Any]:
    """Devolve preços atuais de uma ou mais moedas."""
    if not vs_moeda:
        vs_moeda = _MOEDA_BASE
    ids = _obter_ids_moeda(ids)
    params = {"ids": ",".join(ids), "vs_currencies": vs_moeda}
    data = _pedido("/simple/price", params)
    if not isinstance(data, dict):
        raise ValueError("A API devolveu um formato de resposta inesperado.")
    return data


def preco_moeda(moeda: str, vs_moeda: Union[str, None] = None) -> Dict[str, Any]:
    """Devolve o preço de uma moeda, ex.: {'bitcoin': {'usd': 43210}}."""
    vs = (vs_moeda or _MOEDA_BASE).lower().strip()
    data = precos(moeda, vs)
    try:
        return {"moeda": moeda.lower(), **data[moeda.lower()]}
    except KeyError as exc:
        raise ValueError(f"A API não devolveu dados para '{moeda}'.") from exc


def historia_precio(moeda: str, vs_moeda: Union[str, None] = None, dias: int = 30) -> List[Dict[str, Any]]:
    """Devolve o histórico de preços de uma moeda."""
    if dias <= 0:
        raise ValueError("Número de dias deve ser um inteiro positivo.")

    vs = (vs_moeda or _MOEDA_BASE).lower().strip()
    url_id = urllib.parse.quote(_identificador(moeda), safe="")
    data = _pedido(f"/coins/{url_id}/market_chart", params={"vs_currency": vs, "days": dias})
    if not isinstance(data, dict) or not isinstance(data.get("prices"), list):
        raise ValueError("A API devolveu um formato de histórico inesperado.")
    return data["prices"]  # lista de [timestamp_ms, preço]


def historico_dias(moeda: str, vs_moeda: Union[str, None] = None, dias: int = 30) -> List[Dict[str, Any]]:
    """Devolve o histórico de preços de uma moeda em formato simples."""
    precos_historicos = historia_precio(moeda, vs_moeda, dias)
    return [
        {"data": datetime.fromtimestamp(preco[0] / 1000).strftime("%Y-%m-%d"), "preco": preco[1]}
        for preco in precos_historicos
    ]


def moeda_info(moeda: str) -> Dict[str, Any]:
    """Devolve informação detalhada sobre uma moeda."""
    data = _pedido("/coins/markets", params={"ids": _identificador(moeda), "vs_currency": _MOEDA_BASE})
    if not isinstance(data, list) or not data:
        raise ValueError(f"A API não devolveu dados para '{moeda}'.")
    return data[0]


def taxa_conversao(origem: str, destino: str) -> float:
    """Devolve a taxa de câmbio atual entre duas moedas (ex.: eur -> usd)."""
    origem = _identificador(origem)
    destino = _identificador(destino)
    if origem == destino:
        return 1.0
    if not origem or not destino:
        raise ValueError("Moeda de origem e destino inválida.")

    # A API devolve a taxa indirecta: usa uma moeda de referência (bitcoin)
    # com as duas moedas de destino nos vs_currencies.
    data = _pedido("/simple/price", params={"ids": "bitcoin", "vs_currencies": f"{origem},{destino}"})
    try:
        taxa_origem = float(data["bitcoin"][origem])
        taxa_destino = float(data["bitcoin"][destino])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"A API não devolveu a taxa de câmbio '{origem}'/'{destino}'.") from exc
    if taxa_origem == 0:
        raise ValueError(f"Taxa de câmbio de '{origem}' indisponível.")
    return taxa_destino / taxa_origem