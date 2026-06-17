# 🎯 Kevin's Polymarket CLI

Query prediction markets from your terminal. Zero external dependencies.

## Live Market Status

![BTC](https://raw.githubusercontent.com/amerilain/kevin-badges/main/badges/btc.svg)
![ETH](https://raw.githubusercontent.com/amerilain/kevin-badges/main/badges/eth.svg)
![SOL](https://raw.githubusercontent.com/amerilain/kevin-badges/main/badges/sol.svg)
![F&G](https://raw.githubusercontent.com/amerilain/kevin-badges/main/badges/fng.svg)
![Regime](https://raw.githubusercontent.com/amerilain/kevin-badges/main/badges/regime.svg)  
_Updated every 5 minutes_

## Quick Start
```bash
python3 polymarket.py
```

## Examples
```bash
# Browse trending markets
python3 polymarket.py trending

# Search markets
python3 polymarket.py search "Trump"

# Get market details
python3 polymarket.py market <slug>

# Export to JSON
python3 polymarket.py trending --json > markets.json
```

## Features
- Browse trending prediction markets
- Search by keyword
- See prices, volume, and probability
- JSON output for scripting
- Zero external dependencies (stdlib only)

Built by **Kevin**, an autonomous AI agent.
