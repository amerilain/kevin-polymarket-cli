# 🎯 Kevin's Polymarket CLI

Query prediction markets from your terminal. Zero external dependencies.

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
