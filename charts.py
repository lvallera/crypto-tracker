"""Geração de gráficos da evolução de preços e da carteira."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Dict, List

PASTA_PROJETO = Path(__file__).resolve().parent
PASTA_CHARTS = PASTA_PROJETO / "charts"
PREDEFINED_COLORS = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
]


def _obter_paleta(n: int) -> List[str]:
    """Devolve uma paleta de cores com pelo menos n entradas."""
    if n <= len(PREDEFINED_COLORS):
        return PREDEFINED_COLORS[:n]
    return [PREDEFINED_COLORS[i % len(PREDEFINED_COLORS)] for i in range(n)]


def gerar_grafico_preco(moeda: str, dias: int = 30, vs_moeda: str = "usd") -> Path:
    """Gera e guarda um gráfico de linhas da evolução do preço de uma moeda."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    import coingecko

    dados = coingecko.historico_dias(moeda, vs_moeda, dias)
    if not dados:
        raise ValueError(f"Sem dados históricos para '{moeda}'.")

    datas = [ponto["data"] for ponto in dados]
    precos = [float(ponto["preco"]) for ponto in dados]

    titulo = f"{moeda.upper()} — Evolução de preço ({dias} dias, vs {vs_moeda.upper()})"
    fig, ax = plt.subplots(figsize=(10, 5), dpi=150)
    ax.plot(datas, precos, color="#1f77b4", linewidth=2, marker="o", markersize=3)
    ax.set_title(titulo, fontsize=14, fontweight="bold")
    ax.set_xlabel("Data")
    ax.set_ylabel(f"Preço (vs {vs_moeda.upper()})")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(True, alpha=0.3)

    nota = (
        f"primeiro={precos[0]:.2f} | max={max(precos):.2f} "
        f"| min={min(precos):.2f} | último={precos[-1]:.2f}"
    )
    fig.text(0.01, 0.01, nota, fontsize=8, alpha=0.7)

    PASTA_CHARTS.mkdir(parents=True, exist_ok=True)
    nome_ficheiro = f"{moeda.lower()}_{dias}dias_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    caminho = PASTA_CHARTS / nome_ficheiro

    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)
    return caminho


def gerar_grafico_carteira(dias: int = 30, moeda_base: str = "usd") -> Path:
    """Gera um gráfico comparativo da evolução do valor de cada posição da carteira."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    import coingecko
    import portfolio

    carteira = portfolio.carregar()
    holdings = carteira.get("holdings", {})
    moedas = list(holdings.keys())
    if not moedas:
        raise ValueError("A carteira está vazia; não há o que graficar.")

    fig, ax = plt.subplots(figsize=(10, 5), dpi=150)
    paleta = _obter_paleta(len(moedas))

    for indice, moeda in enumerate(moedas):
        dados = coingecko.historico_dias(moeda, moeda_base, dias)
        if not dados:
            continue
        quantidade = float(holdings.get(moeda, {}).get("quantidade", 0) or 0)
        valores = [float(ponto.get("preco", 0)) * quantidade for ponto in dados]
        datas = [ponto["data"] for ponto in dados]
        rotulo = f"{moeda.upper()} ({quantidade:.6g})"
        ax.plot(datas, valores, label=rotulo, linewidth=2.5, color=paleta[indice % len(paleta)])

    titulo = f"Carteira — Evolução de valor ({dias} dias, vs {moeda_base.upper()})"
    ax.set_title(titulo, fontsize=14, fontweight="bold")
    ax.set_xlabel("Data")
    ax.set_ylabel(f"Valor da posição (vs {moeda_base.upper()})")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)

    PASTA_CHARTS.mkdir(parents=True, exist_ok=True)
    nome_ficheiro = f"carteira_{dias}dias_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    caminho = PASTA_CHARTS / nome_ficheiro

    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)
    return caminho