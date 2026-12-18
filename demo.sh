#!/usr/bin/env bash
# ============================================================
#  Crypto Tracker — tour guiado pela aplicação
#
#  Uso:
#    ./demo.sh              # tour interativo (pausa entre passos)
#    ./demo.sh --rapido     # mostra tudo de uma vez, sem pausas
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"

PY=".venv/bin/python"
if [ ! -x "$PY" ]; then
    echo "Ambiente virtual não encontrado. Criar primeiro:"
    echo "  python3 -m venv .venv"
    echo "  .venv/bin/pip install -r requirements.txt"
    exit 1
fi

RAPIDO=0
[ "${1:-}" = "--rapido" ] && RAPIDO=1

pausa() {
    [ "$RAPIDO" -eq 1 ] && return
    echo ""
    read -r -p "…prima Enter para continuar" _
}

titulo() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  $1"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
}

titulo "1/8  Preços atuais (bitcoin, ethereum, solana, dogecoin)"
"$PY" tracker.py preco bitcoin ethereum solana dogecoin
pausa

titulo "2/8  Adicionar posições à carteira"
"$PY" tracker.py carteira --add bitcoin 0.05
"$PY" tracker.py carteira --add ethereum 1.5
"$PY" tracker.py carteira --add solana 25
"$PY" tracker.py carteira --add dogecoin 10000
pausa

titulo "3/8  Listar posições"
"$PY" tracker.py carteira
pausa

titulo "4/8  Valor atual da carteira (com alertas)"
"$PY" tracker.py valor
pausa

titulo "5/8  Guardar snapshot (histórico)"
"$PY" tracker.py snapshot
pausa

titulo "6/8  Mostrar histórico"
"$PY" tracker.py historico --limite 5
pausa

titulo "7/8  Conversão de moedas"
"$PY" tracker.py converter 100 eur usd
"$PY" tracker.py converter 1000 usd gbp
pausa

titulo "8/8  Gráficos (carteira + solana, 30 dias)"
"$PY" tracker.py grafico --carteira --dias 30
"$PY" tracker.py grafico --moeda solana --dias 30
echo ""
echo "Gráficos guardados na pasta charts/."