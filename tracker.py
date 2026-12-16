#!/usr/bin/env python3
"""Crypto Tracker — acompanha a evolução da tua carteira de criptomoedas.

Uso:
    python tracker.py preco bitcoin ethereum
    python tracker.py carteira
    python tracker.py carteira --add bitcoin 0.5
    python tracker.py carteira --remover dogecoin
    python tracker.py carteira --remover bitcoin 0.2
    python tracker.py valor
    python tracker.py snapshot
    python tracker.py historico [--limite 30]
    python tracker.py grafico --moeda bitcoin --dias 90
    python tracker.py grafico --carteira --dias 30
"""

from __future__ import annotations

import argparse
import sys

import alerts
import charts
import coingecko
import history
import portfolio


def _moeda_base() -> str:
    """Devolve a moeda de referência configurada."""
    return coingecko.MOEDA_BASE


def _fmt_valor(valor: float, moeda: str = "USD") -> str:
    """Formata um valor numérico com duas casas decimais."""
    return f"{valor:,.2f} {moeda}"


def _erro(mensagem: str) -> None:
    """Imprime uma mensagem de erro e termina."""
    print(f"Erro: {mensagem}", file=sys.stderr)
    sys.exit(1)


def _pedir_precos(moedas: list) -> dict:
    """Obtém os preços atuais para uma lista de moedas."""
    if not moedas:
        _erro("Indica pelo menos uma moeda. Ex.: python tracker.py preco bitcoin")
    try:
        return coingecko.precos(moedas, _moeda_base())
    except (ValueError, RuntimeError) as exc:
        _erro(str(exc))


def cmd_preco(args: argparse.Namespace) -> None:
    """Mostra o preço atual de uma ou mais moedas."""
    dados = _pedir_precos(args.moedas)
    vs = args.vs or _moeda_base()

    if len(args.moedas) == 1:
        moeda = args.moedas[0].lower()
        if moeda not in dados:
            _erro(f"Sem dados para '{moeda}'.")
        preco = dados[moeda]
        if not isinstance(preco, dict):
            _erro(f"Formato inesperado na API para '{moeda}'.")
        print(f"{moeda.upper()}:")
        for chave in sorted(preco):
            if chave == vs:
                continue
            print(f"  {chave:>14}: {_fmt_valor(float(preco[chave]), chave.upper())}")
        if vs in preco:
            print(f"  {'TOTAL':>14}: {_fmt_valor(float(preco[vs]), vs.upper())}")
    else:
        for moeda in args.moedas:
            if moeda not in dados:
                continue
            partes = [f"{chave}={float(valor):,.2f}" for chave, valor in sorted(dados[moeda].items())]
            print(f"{moeda.upper()}: {' | '.join(partes)}")


def cmd_carteira(args: argparse.Namespace) -> None:
    """Adiciona, remove ou lista posições da carteira."""
    if args.add:
        moeda, quantidade = args.add[0], float(args.add[1])
        try:
            portfolio.adicionar(moeda, quantidade)
            print(f"Adicionada posição: {moeda.upper()} ({quantidade})")
        except (ValueError, RuntimeError) as exc:
            _erro(str(exc))
        return

    if args.remover:
        moeda = args.remover[0]
        quantidade = float(args.remover[1]) if len(args.remover) > 1 else None
        try:
            portfolio.remover(moeda, quantidade)
            print(f"Posição removida: {moeda.upper()}" + (f" (quantidade: {quantidade})" if quantidade else " (total)"))
        except (ValueError, RuntimeError) as exc:
            _erro(str(exc))
        return

    carteira = portfolio.carregar()
    holdings = carteira.get("holdings", {})
    if not holdings:
        print("A carteira está vazia.")
        print("Adiciona posições com: python tracker.py carteira --add <moeda> <quantidade>")
        return

    print("Posições da carteira:")
    for chave in sorted(holdings):
        quantidade = holdings[chave].get("quantidade", 0)
        print(f"  {chave.upper():>12}: {quantidade}")


def _resumo_carteira(carteira: dict) -> dict:
    """Calcula o resumo da carteira com preços em tempo real."""
    moedas = list(carteira.get("holdings", {}).keys())
    if not moedas:
        _erro("A carteira está vazia. Adiciona posições primeiro.")
    precos = _pedir_precos(moedas)
    resumo = portfolio.total(carteira, precos, _moeda_base())
    if not resumo["total"]:
        _erro("Não foi possível calcular o valor da carteira.")
    return resumo


def _mostrar_alertas(precos_atuais: dict, moeda_base: str) -> None:
    """Compara os preços atuais com o último registado e mostra alertas."""
    regras = alerts.listar()
    if not regras:
        return
    print()
    for regra in regras:
        moeda = regra.get("moeda", "").lower()
        try:
            limiar = abs(float(regra.get("variacao_pct", 0)))
        except (TypeError, ValueError):
            continue
        if limiar <= 0:
            continue
        anterior = history.ultimo_preco_registado(moeda, moeda_base)
        info = precos_atuais.get(moeda, {}) if isinstance(precos_atuais, dict) else {}
        atual = info.get(moeda_base)
        if anterior is None or atual is None:
            continue
        variacao = ((float(atual) - anterior) / anterior) * 100
        if abs(variacao) >= limiar:
            print(f"⚠️  ALERTA: {moeda.upper()} variou {variacao:+.2f}% "
                  f"(limiar de ±{limiar:.0f}%, último registado {anterior:,.2f})")


def cmd_valor(args: argparse.Namespace) -> None:
    """Mostra o valor atual da carteira."""
    resumo = _resumo_carteira(portfolio.carregar())
    for chave in sorted(resumo["valores"]):
        posicao = resumo["valores"][chave]
        print(f"  {chave.upper():>12}: {posicao['quantidade']} × {_fmt_valor(posicao['preco'], posicao['moeda'])} = {_fmt_valor(posicao['valor'], posicao['moeda'])}")
    print(f"\nVALOR TOTAL: {_fmt_valor(resumo['total'], resumo['moeda_base'])}")
    _mostrar_alertas({chave: {resumo['moeda_base']: info['preco']} for chave, info in resumo['valores'].items()}, resumo['moeda_base'])


def cmd_snapshot(args: argparse.Namespace) -> None:
    """Guarda um snapshot da carteira no histórico."""
    carteira = portfolio.carregar()
    try:
        snapshot_id = history.registar_snapshot(carteira, _pedir_precos(list(carteira.get("holdings", {}).keys())), _moeda_base())
    except (ValueError, RuntimeError) as exc:
        _erro(str(exc))
        return
    print(f"Snapshot #{snapshot_id} registado.")


def cmd_historico(args: argparse.Namespace) -> None:
    """Mostra o histórico de snapshots guardados."""
    snapshots = history.listar_snapshots(limite=args.limite)
    if not snapshots:
        print("Sem snapshots registados.")
        print("Cria um com: python tracker.py snapshot")
        return

    for snap in snapshots:
        print(f"  #{snap['id']:>4}  {snap['data_hora']}  TOTAL {snap['total']:>12,.2f} {snap['moeda_base']}")


def cmd_grafico(args: argparse.Namespace) -> None:
    """Gera um gráfico e mostra o caminho do ficheiro."""
    vs = args.vs or _moeda_base()
    try:
        if args.carteira:
            caminho = charts.gerar_grafico_carteira(args.dias, vs)
            descricao = "carteira"
        else:
            caminho = charts.gerar_grafico_preco(args.moeda, args.dias, vs)
            descricao = args.moeda
    except (ValueError, RuntimeError) as exc:
        _erro(str(exc))
        return

    print(f"Gráfico gerado em: {caminho}")
    print(f"Tipo: {descricao} | Dias: {args.dias} | Moeda de referência: {vs.upper()}")


def cmd_converter(args: argparse.Namespace) -> None:
    """Converte um valor entre duas moedas, à taxa de câmbio atual."""
    try:
        taxa = coingecko.taxa_conversao(args.origem, args.para)
    except (ValueError, RuntimeError) as exc:
        _erro(str(exc))
        return
    valor = float(args.valor)
    print(f"{valor:,.2f} {args.origem.upper()} = {valor * taxa:,.2f} {args.para.upper()}")
    print(f"Taxa: 1 {args.origem.upper()} = {taxa:.6f} {args.para.upper()}")


def cmd_alertas(args: argparse.Namespace) -> None:
    """Adiciona, remove ou lista regras de alerta de variação de preço."""
    if args.adicionar:
        moeda = args.adicionar[0]
        try:
            variacao = float(args.adicionar[1])
        except ValueError:
            _erro("A variação tem de ser um número (ex.: 5 ou 2.5).")
            return
        try:
            alerts.adicionar(moeda, variacao)
            print(f"Alerta adicionado: {moeda.upper()} varia ±{abs(variacao):.2f}%")
        except (ValueError, RuntimeError) as exc:
            _erro(str(exc))
        return

    if args.remover:
        try:
            if alerts.remover(args.remover):
                print(f"Alerta removido: {args.remover.upper()}")
            else:
                print(f"Não havia alerta para '{args.remover}'.")
        except (ValueError, RuntimeError) as exc:
            _erro(str(exc))
        return

    regras = alerts.listar()
    if not regras:
        print("Sem regras de alerta configuradas.")
        print("Adiciona com: python tracker.py alertas --adicionar <moeda> <variação_%>")
        return

    print("Regras de alerta:")
    for regra in regras:
        print(f"  {regra.get('moeda', '').upper():>12}: variação de ±{abs(float(regra.get('variacao_pct', 0))):.2f}%")
    print()
    print("Para verificar alertas, usa: python tracker.py valor")


def criar_parser() -> argparse.ArgumentParser:
    """Cria e devolve o parser de argumentos da CLI."""
    parser = argparse.ArgumentParser(
        prog="crypto-tracker",
        description="Acompanha a evolução da tua carteira de criptomoedas (dados da CoinGecko).",
    )
    subparsers = parser.add_subparsers(dest="comando", required=True)

    parser_preco = subparsers.add_parser("preco", help="Mostra o preço atual de uma ou mais moedas.")
    parser_preco.add_argument("moedas", nargs="+", help="Ids ou símbolos das moedas (ex.: bitcoin ethereum solana).")
    parser_preco.add_argument("--vs", default=None, help="Moeda de referência (ex.: eur, gbp).")
    parser_preco.set_defaults(func=cmd_preco)

    parser_carteira = subparsers.add_parser("carteira", help="Adiciona, remove ou lista posições da carteira.")
    parser_carteira.add_argument("--add", nargs=2, metavar=("MOEDA", "QUANTIDADE"), help="Adiciona uma posição (ex.: --add bitcoin 0.5).")
    parser_carteira.add_argument("--remover", nargs="+", metavar="MOEDA [QUANTIDADE]", help="Remove uma posição (ou parte dela).")
    parser_carteira.set_defaults(func=cmd_carteira)

    parser_valor = subparsers.add_parser("valor", help="Mostra o valor atual da carteira.")
    parser_valor.set_defaults(func=cmd_valor)

    parser_snapshot = subparsers.add_parser("snapshot", help="Guarda um snapshot da carteira.")
    parser_snapshot.set_defaults(func=cmd_snapshot)

    parser_historico = subparsers.add_parser("historico", help="Mostra o histórico de snapshots.")
    parser_historico.add_argument("--limite", type=int, default=10, help="Número máximo de snapshots a mostrar.")
    parser_historico.set_defaults(func=cmd_historico)

    parser_grafico = subparsers.add_parser("grafico", help="Gera um gráfico da evolução.")
    parser_grafico.add_argument("--moeda", help="Id da moeda individual a graficar.")
    parser_grafico.add_argument("--carteira", action="store_true", help="Grifa a evolução da carteira.")
    parser_grafico.add_argument("--dias", type=int, default=30, help="Número de dias de histórico.")
    parser_grafico.add_argument("--vs", default=None, help="Moeda de referência.")
    parser_grafico.set_defaults(func=cmd_grafico)

    parser_converter = subparsers.add_parser("converter", help="Converte entre moedas (taxa de câmbio atual).")
    parser_converter.add_argument("valor", type=float, help="Valor a converter.")
    parser_converter.add_argument("origem", help="Moeda de origem (ex.: eur, usd, gbp).")
    parser_converter.add_argument("para", help="Moeda de destino (ex.: usd, eur, jpy).")
    parser_converter.set_defaults(func=cmd_converter)

    parser_alertas = subparsers.add_parser("alertas", help="Adiciona, remove ou lista regras de alerta de variação de preço.")
    parser_alertas.add_argument("--adicionar", nargs=2, metavar=("MOEDA", "VARIAÇÃO_%"), help="Adiciona um alerta (ex.: --adicionar bitcoin 5).")
    parser_alertas.add_argument("--remover", metavar="MOEDA", help="Remove o alerta de uma moeda.")
    parser_alertas.set_defaults(func=cmd_alertas)

    return parser


def main() -> None:
    """Ponto de entrada da CLI."""
    parser = criar_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()