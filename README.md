# Crypto Tracker 📈

Acompanha a evolução da tua carteira de criptomoedas. Usa a API pública da
[CoinGecko](https://www.coingecko.com/en/api) (sem chave obrigatória) e
guarda o histórico de preços localmente para analisares a evolução ao longo do tempo.

## Funcionalidades

- **Preços atuais** de qualquer moeda (bitcoin, ethereum, solana, dogecoin, ...)
- **Carteira pessoal**: defines as tuas holdings (quantidade de cada moeda) e o valor total
- **Histórico local**: cada consulta é guardada em SQLite, podes consultar a evolução
- **Gráficos**: geração de imagens PNG da evolução da carteira ou de qualquer moeda individual

## Instalação

```bash
git clone <este-repositório>
cd crypto-tracker
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuração

Copia o exemplo de configuração e ajusta-o:

```bash
cp config.example.json config.json
```

No `config.json` podes defining:

- **`base_url`**: para uso da API demo da CoinGecko (rate limit baixo, sem chave)
- **`api_key`**: se tiveres uma chave gratuita da CoinGecko
- **`rate_limit`**:_intervalo mínimo entre pedidos (em segundos) para não exceder os limites da API
- **`moeda_base`**: moeda de referência para conversões (ex: `eur`, `usd`, `gbp`)

## Uso

### Preços atuais

```bash
python tracker.py preco bitcoin
python tracker.py preco ethereum solana
```

### Carteira

Define as tua holdings (edita `data/carteira.json` ou usa o comando abaixo):

```bash
python tracker.py carteira --add bitcoin 0.5 --add ethereum 2.0
python tracker.py carteira
```

### Valor atual da carteira

```bash
python tracker.py valor
```

### Histórico e evolução

Guarda um snapshot dos preços atuais:

```bash
python tracker.py snapshot
```

Mostra a evolução guardada:

```bash
python tracker.py historico [--dias 30]
```

### Gráficos

```bash
python tracker.py grafico --moeda bitcoin --dias 90
python tracker.py grafico --carteira --dias 30
```

Os gráficos são guardados em `charts/`.

## Estrutura

```
crypto-tracker/
├── tracker.py       # ponto de entrada (CLI)
├── coingecko.py     # cliente da API CoinGecko (rate limiting)
├── portfolio.py     # gestão da carteira (holdings + valores em tempo real)
├── history.py       # persistência em SQLite (histórico de snapshots)
├── charts.py        # geração de gráficos com matplotlib
├── config.example.json  # exemplo de configuração
├── requirements.txt
└── data/            # criado em tempo de execução (carteira.json + historico.db)
```

## API

A API pública da CoinGecko (sem chave) tem rate limit de ~10-30 calls/minuto
(o plano demo permite 30 calls/minuto). Para limites mais altos, podes criar
uma chave gratuita em [coingecko.com](https://www.coingecko.com/en/api_pricing).

## Licença

MIT