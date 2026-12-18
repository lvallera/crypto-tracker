# Guia do Utilizador

Este guia mostra todos os ecrãs da aplicação com exemplos de output real.

## 1. Preços atuais (`preco`)

```
$ python tracker.py preco bitcoin ethereum solana dogecoin
BITCOIN: usd=45,708.00
ETHEREUM: usd=1,433.56
SOLANA: usd=57.00
DOGECOIN: usd=0.05
```

## 2. Gerir a carteira (`carteira`)

Adicionar posições:

```
$ python tracker.py carteira --add bitcoin 0.05
Adicionada posição: BITCOIN (0.05)

$ python tracker.py carteira --add solana 25
Adicionada posição: SOLANA (25.0)
```

Listar posições:

```
$ python tracker.py carteira
Posições da carteira:
       BITCOIN: 0.05
      DOGECOIN: 10000.0
      ETHEREUM: 1.0
        SOLANA: 25.0
```

Remover posições (total ou parcial):

```
$ python tracker.py carteira --remover ethereum
Posição removida: ETHEREUM (total)

$ python tracker.py carteira --remover bitcoin 0.02
Posição removida: BITCOIN (quantidade: 0.02)
```

## 3. Valor da carteira (`valor`)

```
$ python tracker.py valor
       BITCOIN: 0.05 × 45,708.00 USD = 2,285.40 USD
      DOGECOIN: 10000.0 × 0.05 USD = 460.59 USD
      ETHEREUM: 1.0 × 1,433.56 USD = 1,433.56 USD
        SOLANA: 25.0 × 57.00 USD = 1,425.00 USD

VALOR TOTAL: 5,604.55 USD
```

Se houver alertas ativos, são mostrados no fim:

```
⚠️  ALERTA: SOLANA variou +3.21% (limiar de ±3%, último registado 55.20)
```

## 4. Snapshots (`snapshot` e `historico`)

```
$ python tracker.py snapshot
Snapshot #2 registado.

$ python tracker.py historico
  #   2  2026-12-17 12:00:27  TOTAL     5,604.55 USD
  #   1  2026-12-16 16:06:09  TOTAL     4,109.40 USD
```

## 5. Conversão de moedas (`converter`)

```
$ python tracker.py converter 100 eur usd
100.00 EUR = 107.03 USD
Taxa: 1 EUR = 1.070270 USD

$ python tracker.py converter 50 usd gbp
50.00 USD = 39.10 GBP
Taxa: 1 USD = 0.782019 GBP
```

## 6. Alertas (`alertas`)

```
$ python tracker.py alertas --adicionar solana 3
Alerta adicionado: SOLANA varia ±3.00%

$ python tracker.py alertas
Regras de alerta:
       SOLANA: variação de ±3.00%

Para verificar alertas, usa: python tracker.py valor

$ python tracker.py alertas --remover solana
Alerta removido: SOLANA
```

## 7. Gráficos (`grafico`)

```
$ python tracker.py grafico --moeda solana --dias 30
Gráfico gerado em: charts/solana_30dias_20261218_111356.png

$ python tracker.py grafico --carteira --dias 30
Gráfico gerado em: charts/carteira_30dias_20261218_111356.png
```

Os gráficos mostram a evolução do valor da carteira (normalizado por moeda)
ou o preço de uma única moeda ao longo do tempo.

## Tour guiado

Para uma demonstração interativa de tudo isto de uma vez:

```bash
./demo.sh           # tour interativo
./demo.sh --rapido  # sem pausas
```