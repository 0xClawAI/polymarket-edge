#!/usr/bin/env python3
"""
Filter resolved markets to find true HPB candidates.
HPB = High Probability Bond = markets where one outcome was 95%+ likely.

Since we can't get price history, we identify HPB-suitable markets by:
1. Question patterns that suggest certainty (deadlines, confirmations)
2. Market types known for HPB (policy deadlines, confirmations, etc.)
3. Filtering out 50/50 type markets
"""

import json
import re
from datetime import datetime
import sys

sys.stdout.reconfigure(line_buffering=True)

# Patterns that suggest HIGH PROBABILITY markets (favorite likely existed)
HPB_PATTERNS = [
    r'will .+ before',      # Deadline markets
    r'will .+ by',          # Deadline markets  
    r'will .+ happen',      # Binary outcome
    r'will .+ be confirmed', # Confirmation markets
    r'will .+ announce',    # Announcement markets
    r'will .+ resign',      # Political
    r'will .+ win',         # Winner markets (if resolved, winner was likely favored)
    r'will .+ pass',        # Legislation
    r'will .+ be nominated', # Political
    r'will .+ beat',        # Earnings/performance
    r'supreme court',       # Legal
    r'federal reserve',     # Policy
    r'rate cut',            # Financial
    r'rate hike',           # Financial
    r'tariff',              # Policy
    r'executive order',     # Policy
    r'will trump',          # Trump markets (high certainty either way)
    r'will biden',          # Biden markets
    r'will elon',           # Elon markets
    r'will congress',       # Congressional actions
    r'will the .+ administration', # Government
    r'highest temperature', # Weather (usually predictable)
    r'tsa passengers',      # Statistics
    r'beat quarterly earnings', # Earnings
]

# Patterns that suggest LOW certainty (skip these)
SKIP_PATTERNS = [
    r'khl:', r'nhl:', r'nba:', r'nfl:', r'mlb:', r'mls:',  # Sports leagues
    r'open:', r'vs\.', r'match', r'game \d',  # Match outcomes
    r'winner:', r'set \d', r'total ', r'handicap',  # Sports betting
    r'esport', r'dota', r'counter-strike', r'valorant', r'league of legends',
    r'bitcoin up or down', r'ethereum up or down', r'solana up', r'xrp up',
    r'over/under', r'o/u \d', r'first blood', r'total kills',
]

def is_hpb_candidate(question):
    """Check if question matches HPB patterns."""
    q = question.lower()
    
    # First, check for skip patterns
    for pattern in SKIP_PATTERNS:
        if re.search(pattern, q):
            return False, "skip"
    
    # Then check for HPB patterns
    for pattern in HPB_PATTERNS:
        if re.search(pattern, q):
            return True, pattern
    
    return False, None

def main():
    # Load raw data
    with open("data/resolved-hpb-markets.json") as f:
        data = json.load(f)
    
    raw_markets = data["markets"]
    print(f"Loaded {len(raw_markets)} raw markets")
    
    # Filter for HPB candidates
    hpb_markets = []
    skip_reasons = {}
    match_patterns = {}
    
    for m in raw_markets:
        question = m.get("question", "")
        is_hpb, reason = is_hpb_candidate(question)
        
        if is_hpb:
            m["hpb_pattern"] = reason
            hpb_markets.append(m)
            match_patterns[reason] = match_patterns.get(reason, 0) + 1
        else:
            if reason:
                skip_reasons[reason] = skip_reasons.get(reason, 0) + 1
    
    print(f"\nFiltered to {len(hpb_markets)} HPB candidates")
    
    # Show pattern matches
    print("\nMatched patterns:")
    for pattern, count in sorted(match_patterns.items(), key=lambda x: -x[1])[:10]:
        print(f"  {pattern}: {count}")
    
    # Categorize by type
    categories = {
        "politics": [],
        "policy": [],
        "earnings": [],
        "weather": [],
        "events": [],
        "other": []
    }
    
    for m in hpb_markets:
        q = m["question"].lower()
        if any(kw in q for kw in ['trump', 'biden', 'congress', 'senate', 'house', 'president', 'election', 'governor', 'nominee']):
            categories["politics"].append(m)
        elif any(kw in q for kw in ['rate', 'fed', 'tariff', 'policy', 'executive order', 'administration']):
            categories["policy"].append(m)
        elif 'earnings' in q or 'beat quarterly' in q:
            categories["earnings"].append(m)
        elif 'temperature' in q or 'weather' in q:
            categories["weather"].append(m)
        elif any(kw in q for kw in ['before', 'by', 'announce', 'confirm']):
            categories["events"].append(m)
        else:
            categories["other"].append(m)
    
    # Print category breakdown
    print("\nBy category:")
    for cat, markets in categories.items():
        print(f"  {cat}: {len(markets)}")
    
    # Sample from each category
    print("\n" + "=" * 60)
    print("SAMPLE MARKETS BY CATEGORY")
    print("=" * 60)
    
    for cat, markets in categories.items():
        if markets:
            print(f"\n{cat.upper()} ({len(markets)} markets):")
            for m in markets[:3]:
                vol = m.get("volume", 0)
                winner = m.get("winning_outcome", "?")
                print(f"  • {m['question'][:70]}...")
                print(f"    Winner: {winner} | Vol: ${vol:,.0f}")
    
    # Build output
    output = {
        "generated": datetime.now().isoformat(),
        "criteria": {
            "min_volume": 5000,
            "days_back": 90,
            "filter": "HPB pattern matching",
            "note": "Markets where one outcome was likely 95%+ (based on question patterns)"
        },
        "summary": {
            "total_markets": len(hpb_markets),
            "by_category": {cat: len(mkts) for cat, mkts in categories.items()},
            "patterns_matched": match_patterns
        },
        "markets": hpb_markets
    }
    
    # Save
    output_path = "data/resolved-hpb-markets.json"
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)
    
    print(f"\n✓ Saved {len(hpb_markets)} HPB markets to {output_path}")
    
    if len(hpb_markets) >= 50:
        print(f"\n✅ SUCCESS: {len(hpb_markets)} markets meets 50+ requirement")
        return 0
    else:
        print(f"\n⚠️ Need more markets. Only {len(hpb_markets)} found.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
