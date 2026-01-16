"""Ticker detection service using regex-based pattern matching.

MVP Approach: We extract potential tickers using regex and exclude known false positives.
We do NOT validate against a whitelist of tickers to avoid missing new/obscure stocks.
Invalid tickers will fail gracefully when we try to fetch their price.

This module is designed to be replaceable with LLM-based detection in the future.
"""

import re
from typing import List, Set

# Pattern matches $TICKER format (most reliable) and standalone TICKER-like strings
# Group 1: $TICKER format (e.g., $AAPL)
# Group 2: standalone TICKER format (e.g., AAPL)
TICKER_PATTERN = re.compile(r'\$([A-Z]{1,5})\b|\b([A-Z]{2,5})\b')

# Common false positives to exclude (WSB slang, common words, etc.)
EXCLUDE_WORDS: Set[str] = {
    # Single letters and common words
    'I', 'A', 'AM', 'PM', 'OR', 'AN', 'AS', 'AT', 'BE', 'BY', 'DO', 'GO', 'IF',
    'IN', 'IS', 'IT', 'ME', 'MY', 'NO', 'OF', 'ON', 'SO', 'TO', 'UP', 'US', 'WE',
    'HE', 'OK', 'HI', 'OH', 'AH', 'UM', 'EH',
    
    # Common English words that look like tickers
    'THE', 'AND', 'FOR', 'ARE', 'BUT', 'NOT', 'YOU', 'ALL', 'CAN', 'HAD', 'HER',
    'WAS', 'ONE', 'OUR', 'OUT', 'HAS', 'HIS', 'HOW', 'MAN', 'NEW', 'NOW', 'OLD',
    'SEE', 'WAY', 'WHO', 'BOY', 'DID', 'GET', 'HIM', 'LET', 'PUT', 'SAY', 'SHE',
    'TOO', 'USE', 'DAY', 'GOT', 'MAY', 'END', 'BIG', 'TOP', 'LOW', 'ANY', 'OWN',
    'JUST', 'LIKE', 'MAKE', 'KNOW', 'BACK', 'ONLY', 'COME', 'OVER', 'SUCH', 'SOME',
    'THAN', 'THEM', 'THEN', 'VERY', 'WHEN', 'WHAT', 'BEEN', 'HAVE', 'MORE', 'FROM',
    'THIS', 'THAT', 'WITH', 'ALSO', 'WILL', 'WERE', 'EACH', 'MUCH', 'NEED',
    
    # WSB/Reddit slang
    'DD', 'CEO', 'IPO', 'ATH', 'EOD', 'IMO', 'YOLO', 'FOMO', 'HODL', 'BTFD',
    'OP', 'TL', 'DR', 'TLDR', 'ELI', 'ELIA', 'OG', 'IV', 'DTE', 'OTM', 'ITM', 'ATM',
    'NGL', 'TBH', 'SMH', 'FUD', 'MOAR', 'STFU', 'LMAO', 'ROFL', 'LOL', 'WTF',
    'DFV', 'DTCC', 'NFT', 'APE', 'APES', 'GME', 'AMC',  # Keep these? They're meme stocks
    'FD', 'FDS', 'LEAPS', 'LEAP', 'PUT', 'PUTS', 'CALL', 'HOLD', 'SELL', 'BUY',
    'LONG', 'MOON', 'PUMP', 'DUMP', 'BAGS', 'BEAR', 'BULL', 'DIP', 'DIPS', 'GAIN',
    'LOSS', 'TENDIES', 'TENDY', 'WSB', 'REEEE', 'REEE',
    
    # Finance terms that aren't tickers
    'ETF', 'ETFS', 'SEC', 'FED', 'GDP', 'CPI', 'PE', 'EPS', 'ROI', 'YOY', 'QOQ', 'MOM',
    'EBITDA', 'P/E', 'RSI', 'MACD', 'SMA', 'EMA', 'TA', 'FA', 'DCF', 'NAV', 'AUM',
    'IPO', 'IPOS', 'SPAC', 'SPACS', 'M&A', 'M/A', 'CEO', 'CFO', 'COO', 'CTO',
    'NYSE', 'NASDAQ', 'OTC', 'PINK',
    
    # Time/date related
    'EST', 'PST', 'UTC', 'GMT', 'EOW', 'EOM', 'EOY', 'EOD', 'MON', 'TUE', 'WED',
    'THU', 'FRI', 'SAT', 'SUN', 'JAN', 'FEB', 'MAR', 'APR', 'JUN', 'JUL', 'AUG',
    'SEP', 'OCT', 'NOV', 'DEC',
    
    # Common abbreviations
    'USA', 'UK', 'EU', 'IMF', 'USD', 'EUR', 'GBP', 'JPY', 'CAD', 'AUD', 'NZD',
    'CNY', 'CHF', 'PDF', 'HTML', 'CSS', 'API', 'URL', 'CEO', 'VP', 'HR', 'IT',
    'PR', 'TV', 'PC', 'AI', 'ML', 'VR', 'AR', 'NYC', 'LA', 'SF', 'DC', 'UK',
    
    # Reddit-specific
    'EDIT', 'TLDR', 'TIL', 'AMA', 'NSFW', 'OC', 'CMV', 'ETC', 'BTW', 'AFAIK',
    'IIRC', 'IMHO', 'IMO', 'FWIW', 'LMFTFY', 'TIA', 'ICYMI', 'FYI',
    
    # Common typos and variations
    'LOL', 'LMAO', 'WTF', 'OMG', 'IDK', 'IRL', 'ASAP', 'RN', 'ATM', 'PS', 'PPS',
}

# Known valid tickers that might be in the exclude list
# These are popular enough that we want to keep them
INCLUDE_TICKERS: Set[str] = {
    # Popular meme stocks - keep these as they're commonly discussed
    'GME', 'AMC', 'BB', 'NOK', 'PLTR', 'TSLA', 'NIO', 'WISH', 'CLOV', 'SOFI',
    # Major tech stocks
    'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'META', 'NVDA', 'AMD', 'INTC',
    # Other popular stocks
    'SPY', 'QQQ', 'VTI', 'VOO', 'ARKK', 'DIS', 'NFLX', 'PYPL', 'SQ', 'COIN',
}


def extract_tickers(text: str) -> List[str]:
    """
    Extract potential stock tickers from text.
    
    This is the MVP approach - we accept all matches except known false positives.
    We do NOT validate against a list of valid tickers to avoid missing new/obscure stocks.
    Invalid tickers will fail gracefully when we try to fetch their price.
    
    Args:
        text: The text to extract tickers from (post title, body, or comment)
        
    Returns:
        List of unique ticker symbols found in the text
    
    Examples:
        >>> extract_tickers("I'm buying $AAPL and TSLA tomorrow!")
        ['AAPL', 'TSLA']
        >>> extract_tickers("This is a YOLO play on GME")
        ['GME']
    """
    if not text:
        return []
    
    matches = TICKER_PATTERN.findall(text)
    tickers: List[str] = []
    seen: Set[str] = set()
    
    for match in matches:
        # Match is a tuple (group1, group2) - one will be empty
        ticker = match[0] or match[1]
        
        # Skip if already seen
        if ticker in seen:
            continue
        seen.add(ticker)
        
        # Include if it's a known valid ticker (overrides exclusion)
        if ticker in INCLUDE_TICKERS:
            tickers.append(ticker)
            continue
        
        # Exclude known false positives
        if ticker in EXCLUDE_WORDS:
            continue
        
        tickers.append(ticker)
    
    return tickers


def extract_tickers_with_context(text: str) -> List[dict]:
    """
    Extract tickers with surrounding context for future sentiment analysis.
    
    This function is designed to support future LLM-based sentiment detection
    by providing the context around each ticker mention.
    
    Args:
        text: The text to extract tickers from
        
    Returns:
        List of dicts with 'ticker', 'context', and 'has_dollar_sign' keys
    """
    if not text:
        return []
    
    results = []
    seen: Set[str] = set()
    
    # Find all matches with their positions
    for match in TICKER_PATTERN.finditer(text):
        ticker = match.group(1) or match.group(2)
        has_dollar_sign = match.group(1) is not None
        
        # Skip duplicates and exclusions (unless known valid)
        if ticker in seen:
            continue
        if ticker not in INCLUDE_TICKERS and ticker in EXCLUDE_WORDS:
            continue
        
        seen.add(ticker)
        
        # Extract surrounding context (50 chars before and after)
        start = max(0, match.start() - 50)
        end = min(len(text), match.end() + 50)
        context = text[start:end]
        
        results.append({
            'ticker': ticker,
            'context': context,
            'has_dollar_sign': has_dollar_sign,
            'position': match.start(),
        })
    
    return results
