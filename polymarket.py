#!/usr/bin/env python3
"""
polymarket-cli.py — Zero-dependency Polymarket CLI

Query Polymarket prediction markets from the command line.
Uses only Python standard library (urllib, json, argparse).

Usage:
    python3 polymarket-cli.py --top                # Top markets by 24h volume
    python3 polymarket-cli.py --search "bitcoin"   # Search markets
    python3 polymarket-cli.py --slug "will-trump-win"  # Specific market
    python3 polymarket-cli.py --events             # List all events
    python3 polymarket-cli.py --trending           # Trending markets
    python3 polymarket-cli.py --volume-spike --threshold 50000  # Markets with volume spikes
"""

import json
import urllib.request
import urllib.parse
import sys
import argparse
from datetime import datetime, timezone
from collections import defaultdict

API_BASE = "https://gamma-api.polymarket.com"


def api_get(path, params=None):
    """Make a GET request to Polymarket API. Returns parsed JSON."""
    url = f"{API_BASE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "polymarket-cli/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        print(f"  ⚠️  API error {e.code}: {e.reason}", file=sys.stderr)
        return None
    except urllib.error.URLError as e:
        print(f"  ⚠️  Connection error: {e.reason}", file=sys.stderr)
        return None


def format_price(price_str):
    """Convert string price to percentage."""
    try:
        p = float(price_str) * 100
        return f"{p:.1f}%"
    except (ValueError, TypeError):
        return "N/A"


def format_volume(vol_str):
    """Format volume with K/M/B suffixes."""
    try:
        v = float(vol_str)
        if v >= 1_000_000_000:
            return f"${v/1_000_000_000:.2f}B"
        if v >= 1_000_000:
            return f"${v/1_000_000:.2f}M"
        if v >= 1_000:
            return f"${v/1_000:.1f}K"
        return f"${v:.0f}"
    except (ValueError, TypeError):
        return "N/A"


def cmd_top(args):
    """Show top markets by 24h volume."""
    markets = api_get("/markets", {
        "closed": "false",
        "limit": str(args.limit or 20),
        "order": "volume_24hr",
        "direction": "desc",
    })
    if not markets:
        print("❌ No markets found or API error.")
        return

    print(f"\n📈 Top {len(markets)} Markets by 24h Volume\n")
    print(f"{'':4s} {'Market':<60s} {'Yes':>8s} {'No':>8s} {'24h Vol':>12s} {'Total Vol':>12s}")
    print("-" * 108)
    for i, m in enumerate(markets, 1):
        question = m.get("question", "?")
        if len(question) > 57:
            question = question[:54] + "..."
        outcomes = m.get("outcomes", '["Yes","No"]')
        try:
            outcomes = json.loads(outcomes) if isinstance(outcomes, str) else outcomes
        except json.JSONDecodeError:
            outcomes = ["Yes", "No"]

        prices_json = m.get("outcomePrices", '["0.5","0.5"]')
        try:
            prices = json.loads(prices_json) if isinstance(prices_json, str) else prices_json
        except json.JSONDecodeError:
            prices = ["0.5", "0.5"]

        yes_price = format_price(prices[0]) if len(prices) > 0 else "N/A"
        no_price = format_price(prices[1]) if len(prices) > 1 else "N/A"
        vol_24h = format_volume(m.get("volume24hr", "0"))
        vol_total = format_volume(m.get("volume", "0"))

        print(f"{i:3d}. {question:<57s} {yes_price:>8s} {no_price:>8s} {vol_24h:>12s} {vol_total:>12s}")


def cmd_search(args):
    """Search markets by keyword."""
    # Gamma API tag search is unreliable. Always fetch a wide set and client-filter.
    all_markets = api_get("/markets", {"closed": "false", "limit": "200", "order": "volume_24hr", "direction": "desc"})
    if all_markets:
        q = args.query.lower()
        markets = [m for m in all_markets if q in m.get("question", "").lower() or
                   q in m.get("description", "").lower() or
                   q in m.get("slug", "").lower()]
    else:
        markets = None

    if not markets:
        print(f"❌ No markets found matching '{args.query}'")
        return

    print(f"\n🔍 {len(markets)} market(s) matching '{args.query}'\n")
    print(f"{'':4s} {'Market':<60s} {'Yes':>8s} {'No':>8s} {'24h Vol':>12s}")
    print("-" * 92)
    for i, m in enumerate(markets[:args.limit if args.limit else 15], 1):
        question = m.get("question", "?")
        if len(question) > 57:
            question = question[:54] + "..."
        prices_json = m.get("outcomePrices", '["0.5","0.5"]')
        try:
            prices = json.loads(prices_json) if isinstance(prices_json, str) else prices_json
        except json.JSONDecodeError:
            prices = ["0.5", "0.5"]
        yes_price = format_price(prices[0]) if len(prices) > 0 else "N/A"
        no_price = format_price(prices[1]) if len(prices) > 1 else "N/A"
        vol_24h = format_volume(m.get("volume24hr", "0"))
        print(f"{i:3d}. {question:<57s} {yes_price:>8s} {no_price:>8s} {vol_24h:>12s}")


def cmd_slug(args):
    """Show detailed info for a market by slug."""
    markets = api_get("/markets", {"slug": args.slug})
    if not markets:
        print(f"❌ No market found with slug '{args.slug}'")
        return

    m = markets[0]
    print(f"\n📊 {m.get('question', '?')}\n")
    print(f"  Slug:         {m.get('slug', 'N/A')}")
    print(f"  Condition ID: {m.get('conditionId', 'N/A')}")
    print(f"  Token ID:     {m.get('tokenId', 'N/A')}")

    prices_json = m.get("outcomePrices", '["0.5","0.5"]')
    try:
        prices = json.loads(prices_json) if isinstance(prices_json, str) else prices_json
    except json.JSONDecodeError:
        prices = ["0.5", "0.5"]

    outcomes_json = m.get("outcomes", '["Yes","No"]')
    try:
        outcomes = json.loads(outcomes_json) if isinstance(outcomes_json, str) else outcomes_json
    except json.JSONDecodeError:
        outcomes = ["Yes", "No"]

    print(f"\n  Prices:")
    for i, outcome in enumerate(outcomes):
        price = format_price(prices[i]) if i < len(prices) else "N/A"
        print(f"    {outcome}: {price}")

    print(f"\n  Volume (24h):  {format_volume(m.get('volume24hr', '0'))}")
    print(f"  Volume (total): {format_volume(m.get('volume', '0'))}")
    print(f"  Liquidity:    {format_volume(m.get('liquidity', '0'))}")
    print(f"  Spread:       {m.get('spread', 'N/A')}")
    print(f"  Start Date:   {m.get('startDate', 'N/A')}")
    print(f"  End Date:     {m.get('endDate', 'N/A')}")
    print(f"  Closed:       {m.get('closed', 'N/A')}")
    print(f"  Neg Risk:     {m.get('negRisk', 'N/A')}")

    description = m.get("description", "")
    if description:
        print(f"\n  Description:")
        # Strip HTML tags for cleaner display
        import re
        clean_desc = re.sub(r'<[^>]+>', '', description)
        for line in clean_desc.strip().split('\n'):
            print(f"    {line.strip()}")


def cmd_events(args):
    """List all events (grouped markets)."""
    events = api_get("/events", {"limit": str(args.limit or 20)})
    if not events:
        print("❌ No events found.")
        return

    print(f"\n🏟️  Top {len(events)} Events\n")
    for i, ev in enumerate(events, 1):
        title = ev.get("title", ev.get("question", "?"))
        if len(title) > 60:
            title = title[:57] + "..."
        markets = ev.get("markets", [])
        volume = format_volume(ev.get("volume", "0"))
        print(f"  {i:2d}. {title:<58s} Vol: {volume:>10s} | {len(markets)} markets")


def cmd_trending(args):
    """Show trending markets (high volume + recent activity)."""
    markets = api_get("/markets", {
        "closed": "false",
        "limit": str(args.limit or 20),
        "order": "volume",
        "direction": "desc",
    })
    if not markets:
        print("❌ No trending markets found.")
        return

    # Filter for markets with significant recent volume
    trending = [m for m in markets if m.get("volume24hr") and float(m.get("volume24hr", "0")) > 10000]

    print(f"\n🔥 {len(trending)} Trending Markets (24h vol > $10K)\n")
    print(f"{'':4s} {'Market':<55s} {'Yes':>8s} {'No':>8s} {'24h Vol':>12s} {'Total':>12s}")
    print("-" * 103)
    for i, m in enumerate(trending[:args.limit if args.limit else 20], 1):
        question = m.get("question", "?")
        if len(question) > 52:
            question = question[:49] + "..."
        prices_json = m.get("outcomePrices", '["0.5","0.5"]')
        try:
            prices = json.loads(prices_json) if isinstance(prices_json, str) else prices_json
        except json.JSONDecodeError:
            prices = ["0.5", "0.5"]
        yes_price = format_price(prices[0]) if len(prices) > 0 else "N/A"
        no_price = format_price(prices[1]) if len(prices) > 1 else "N/A"
        vol_24h = format_volume(m.get("volume24hr", "0"))
        vol_total = format_volume(m.get("volume", "0"))
        print(f"{i:3d}. {question:<52s} {yes_price:>8s} {no_price:>8s} {vol_24h:>12s} {vol_total:>12s}")


def cmd_volume_spike(args):
    """Detect markets with unusual volume spikes."""
    threshold = args.threshold or 50000
    markets = api_get("/markets", {
        "closed": "false",
        "limit": "200",
        "order": "volume_24hr",
        "direction": "desc",
    })
    if not markets:
        print("❌ No markets found.")
        return

    # Markets where 24h volume is a significant % of total volume
    spikes = []
    for m in markets:
        vol_24h = float(m.get("volume24hr", "0"))
        vol_total = float(m.get("volume", "0"))
        if vol_24h >= threshold and vol_total > 0:
            ratio = vol_24h / vol_total
            if ratio > 0.2:  # 24h volume > 20% of total = spike
                spikes.append((m, ratio))

    spikes.sort(key=lambda x: x[1], reverse=True)

    if not spikes:
        print(f"✅ No volume spikes detected above ${threshold:,} threshold.")
        return

    print(f"\n⚡ Volume Spike Detected! ({len(spikes)} markets with 24h > 20% of total)\n")
    print(f"{'':4s} {'Market':<55s} {'24h Vol':>12s} {'Total Vol':>12s} {'Spike Ratio':>12s}")
    print("-" * 99)
    for i, (m, ratio) in enumerate(spikes[:20], 1):
        question = m.get("question", "?")
        if len(question) > 52:
            question = question[:49] + "..."
        vol_24h = format_volume(m.get("volume24hr", "0"))
        vol_total = format_volume(m.get("volume", "0"))
        print(f"{i:3d}. {question:<52s} {vol_24h:>12s} {vol_total:>12s} {ratio*100:>10.0f}%")


def cmd_arbitrage(args):
    """Find arbitrage opportunities across related markets."""
    threshold = args.threshold or 5
    # Get high-volume markets
    markets = api_get("/markets", {
        "closed": "false",
        "limit": "100",
        "order": "volume_24hr",
        "direction": "desc",
    })
    if not markets:
        print("❌ No markets found.")
        return

    print(f"\n🔀 Arbitrage Scan: Markets where Yes+No ≠ 100%\n")
    found = 0
    for m in markets:
        prices_json = m.get("outcomePrices", '["0.5","0.5"]')
        try:
            prices = json.loads(prices_json) if isinstance(prices_json, str) else prices_json
        except json.JSONDecodeError:
            continue
        if len(prices) < 2:
            continue
        try:
            yes_p = float(prices[0])
            no_p = float(prices[1])
        except (ValueError, TypeError):
            continue
        total = yes_p + no_p
        diff = abs(total - 1.0) * 100
        if diff >= threshold:
            question = m.get("question", "?")
            if len(question) > 55:
                question = question[:52] + "..."
            print(f"  {question:<55s} Yes: {yes_p*100:>5.1f}% No: {no_p*100:>5.1f}% Sum: {total*100:>5.1f}% (Δ{diff:.1f}%)")
            found += 1

    if found == 0:
        print("  ✅ No arbitrage opportunities found.")
    else:
        print(f"\n  ⚡ {found} potential arbitrage opportunities detected!")


def cmd_summary(args):
    """Show market summary: categories, volumes, trends."""
    markets = api_get("/markets", {"closed": "false", "limit": "200", "order": "volume_24hr", "direction": "desc"})
    if not markets:
        print("❌ No data.")
        return

    total_vol_24h = sum(float(m.get("volume24hr", 0)) for m in markets)
    total_vol_all = sum(float(m.get("volume", 0)) for m in markets)
    active_markets = len(markets)

    # Categorize by tags/description
    categories = defaultdict(lambda: {"count": 0, "vol": 0.0})
    for m in markets:
        tags_str = m.get("tags", "") or m.get("description", "") or ""
        tags = tags_str.lower()
        vol = float(m.get("volume24hr", 0))
        if any(w in tags for w in ["crypto", "bitcoin", "ethereum", "defi"]):
            categories["crypto"]["count"] += 1
            categories["crypto"]["vol"] += vol
        elif any(w in tags for w in ["trump", "election", "political", "democrat", "republican"]):
            categories["politics"]["count"] += 1
            categories["politics"]["vol"] += vol
        elif any(w in tags for w in ["sports", "football", "soccer", "nba", "nfl", "fifa", "world cup"]):
            categories["sports"]["count"] += 1
            categories["sports"]["vol"] += vol
        elif any(w in tags for w in ["science", "tech", "ai", "space", "climate"]):
            categories["science/tech"]["count"] += 1
            categories["science/tech"]["vol"] += vol
        else:
            categories["other/misc"]["count"] += 1
            categories["other/misc"]["vol"] += vol

    print(f"\n📊 Polymarket Summary ({datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')})\n")
    print(f"  Active Markets: {active_markets}")
    print(f"  24h Volume:    {format_volume(str(total_vol_24h))}")
    print(f"  Total Volume:  {format_volume(str(total_vol_all))}")
    print(f"\n  Category Breakdown (by 24h volume):")
    for cat, data in sorted(categories.items(), key=lambda x: x[1]["vol"], reverse=True):
        pct = (data["vol"] / total_vol_24h * 100) if total_vol_24h > 0 else 0
        bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
        print(f"    {cat:<15s} {format_volume(str(data['vol'])):>10s} {pct:>5.1f}% {bar} ({data['count']} markets)")


def cmd_watch(args):
    """Watch mode: monitor markets for price changes, volume spikes, and arbitrage."""
    interval = args.interval or 60
    limit = args.limit or 20
    show_all = args.all

    print(f"\n🔭 Polymarket Watch Mode (polling every {interval}s)\n")
    print(f"  Watching top {limit} markets for changes...")
    print(f"  Press Ctrl+C to stop.\n")

    prev = {}
    while True:
        markets = api_get("/markets", {
            "closed": "false",
            "limit": str(limit),
            "order": "volume_24hr",
            "direction": "desc",
        })
        if not markets:
            print(f"  [{datetime.now(timezone.utc).strftime('%H:%M:%S')}] ⚠️  API error, retrying...")
            import time as time_mod
            time_mod.sleep(interval)
            continue

        alerts = []
        for m in markets:
            mid = m.get("id", "")
            question = m.get("question", "?")[:50]
            prices_json = m.get("outcomePrices", '["0.5","0.5"]')
            try:
                prices = json.loads(prices_json) if isinstance(prices_json, str) else prices_json
            except json.JSONDecodeError:
                continue
            if len(prices) < 2:
                continue
            try:
                yes_p = float(prices[0]) * 100
            except (ValueError, TypeError):
                continue

            vol_24h = float(m.get("volume24hr", "0"))

            if mid in prev:
                old_yes, old_vol = prev[mid]
                price_change = abs(yes_p - old_yes)
                vol_change = vol_24h - old_vol if vol_24h >= old_vol else 0

                if price_change >= args.price_threshold and show_all:
                    direction = "📈" if yes_p > old_yes else "📉"
                    alerts.append(f"  {direction} {question:<48s} {old_yes:>5.1f}% → {yes_p:>5.1f}% (Δ{price_change:+.1f}%)")
                elif price_change >= args.price_threshold * 2:
                    direction = "🔴" if abs(yes_p - old_yes) > 10 else "📊"
                    alerts.append(f"  {direction} {question:<48s} {old_yes:>5.1f}% → {yes_p:>5.1f}% (Δ{price_change:+.1f}%)")

                if vol_change >= args.vol_threshold and show_all:
                    alerts.append(f"  ⚡ Volume: {question:<48s} +{format_volume(str(vol_change)):>10s} in {interval}s")
            else:
                if show_all:
                    alerts.append(f"  🆕 {question:<48s} Yes: {yes_p:>5.1f}% Vol: {format_volume(str(vol_24h))}")

            prev[mid] = (yes_p, vol_24h)

        # Arbitrage scan
        arb_count = 0
        arb_strs = []
        for m in markets:
            prices_json = m.get("outcomePrices", '["0.5","0.5"]')
            try:
                prices = json.loads(prices_json) if isinstance(prices_json, str) else prices_json
            except json.JSONDecodeError:
                continue
            if len(prices) < 2:
                continue
            try:
                total = float(prices[0]) + float(prices[1])
            except (ValueError, TypeError):
                continue
            diff = abs(total - 1.0) * 100
            if diff >= (args.arb_threshold or 5):
                q = m.get("question", "?")[:45]
                arb_strs.append(f"    {q:<45s} Δ{diff:.1f}%")
                arb_count += 1

        timestamp = datetime.now(timezone.utc).strftime('%H:%M:%S UTC')
        changes = len(alerts)
        if changes > 0 or show_all:
            print(f"\n─── {timestamp} — {changes} change(s), {arb_count} arb opp(s) ───")
            for a in alerts:
                print(a)
            if arb_count > 0:
                print(f"  🔀 Arbitrage ({arb_count}):")
                for a in arb_strs[:3]:
                    print(a)
            if show_all:
                summary_mcap = sum(float(m.get("volume24hr", "0")) for m in markets)
                print(f"  📊 Pool 24h Vol: {format_volume(str(summary_mcap))}")
        else:
            print(f"  [{timestamp}] ✓ No significant changes")

        import time as time_mod
        time_mod.sleep(interval)


def main():
    parser = argparse.ArgumentParser(
        description="Polymarket CLI — Query Polymarket prediction markets",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Top markets
    p_top = subparsers.add_parser("top", help="Top markets by 24h volume")
    p_top.add_argument("-n", "--limit", type=int, default=20, help="Number of markets (default: 20)")

    # Search
    p_search = subparsers.add_parser("search", help="Search markets by keyword")
    p_search.add_argument("query", help="Search term")
    p_search.add_argument("-n", "--limit", type=int, default=15, help="Max results (default: 15)")

    # Slug
    p_slug = subparsers.add_parser("slug", help="Show market details by slug")
    p_slug.add_argument("slug", help="Market slug (e.g., 'will-trump-win-the-2024-election')")

    # Events
    p_events = subparsers.add_parser("events", help="List all events")
    p_events.add_argument("-n", "--limit", type=int, default=20, help="Number of events (default: 20)")

    # Trending
    p_trending = subparsers.add_parser("trending", help="Show trending markets (high recent volume)")
    p_trending.add_argument("-n", "--limit", type=int, default=20, help="Max results (default: 20)")

    # Volume spike
    p_spike = subparsers.add_parser("volume-spike", help="Detect unusual volume spikes")
    p_spike.add_argument("-t", "--threshold", type=float, default=50000, help="Minimum 24h volume threshold (default: 50000)")

    # Arbitrage
    p_arb = subparsers.add_parser("arbitrage", help="Find arbitrage opportunities (Yes+No ≠ 100%)")
    p_arb.add_argument("-t", "--threshold", type=float, default=5, help="Minimum deviation threshold % (default: 5)")

    # Watch mode
    p_watch = subparsers.add_parser("watch", help="Watch mode: monitor markets for changes")
    p_watch.add_argument("-i", "--interval", type=int, default=60, help="Polling interval in seconds (default: 60)")
    p_watch.add_argument("-n", "--limit", type=int, default=20, help="Number of markets to watch (default: 20)")
    p_watch.add_argument("-p", "--price-threshold", type=float, default=2.0, help="Price change threshold %% (default: 2.0)")
    p_watch.add_argument("-v", "--vol-threshold", type=float, default=50000, help="Volume change threshold $ (default: 50000)")
    p_watch.add_argument("-a", "--arb-threshold", type=float, default=5, help="Arbitrage deviation %% (default: 5)")
    p_watch.add_argument("--all", action="store_true", help="Show all updates, not just significant changes")

    # Summary
    subparsers.add_parser("summary", help="Market summary with category breakdown")

    # If no subcommand, default to "top"
    if len(sys.argv) == 1:
        args = parser.parse_args(["top"])
    else:
        args = parser.parse_args()

    commands = {
        "top": cmd_top,
        "search": cmd_search,
        "slug": cmd_slug,
        "events": cmd_events,
        "trending": cmd_trending,
        "volume-spike": cmd_volume_spike,
        "arbitrage": cmd_arbitrage,
        "summary": cmd_summary,
        "watch": cmd_watch,
    }

    cmd = commands.get(args.command)
    if cmd:
        cmd(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
