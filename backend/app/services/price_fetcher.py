"""Price fetching service using yfinance.

Handles fetching stock prices at specific dates and current prices.
Includes caching to avoid excessive API calls.
"""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional, Dict, Tuple
from functools import lru_cache

import yfinance as yf

logger = logging.getLogger(__name__)


class PriceFetcher:
    """Fetches stock prices using yfinance with caching."""
    
    def __init__(self, cache_ttl_seconds: int = 3600):
        """
        Initialize the price fetcher.
        
        Args:
            cache_ttl_seconds: How long to cache price data (default: 1 hour)
        """
        self.cache_ttl = cache_ttl_seconds
        self._price_cache: Dict[str, Tuple[datetime, Dict]] = {}
    
    def get_price_at_date(self, ticker: str, date: datetime) -> Optional[Decimal]:
        """
        Get the closing price of a stock on a specific date.
        
        Uses adjusted close to account for splits and dividends.
        If the exact date is not available (weekend/holiday), it will
        return the closest available price within 5 trading days.
        
        Args:
            ticker: Stock ticker symbol (e.g., 'AAPL')
            date: The date to get the price for
            
        Returns:
            The closing price as a Decimal, or None if unavailable
        """
        try:
            stock = yf.Ticker(ticker)
            
            # Fetch a range of dates to handle weekends/holidays
            start_date = date - timedelta(days=1)
            end_date = date + timedelta(days=7)
            
            hist = stock.history(start=start_date, end=end_date)
            
            if hist.empty:
                logger.warning(f"No price data found for {ticker} around {date}")
                return None
            
            # Try to get the exact date first
            date_str = date.strftime('%Y-%m-%d')
            if date_str in hist.index.strftime('%Y-%m-%d'):
                idx = hist.index.strftime('%Y-%m-%d').tolist().index(date_str)
                price = hist['Close'].iloc[idx]
            else:
                # Get the first available price after the date
                price = hist['Close'].iloc[0]
            
            return Decimal(str(round(price, 4)))
            
        except Exception as e:
            logger.error(f"Error fetching price for {ticker} at {date}: {e}")
            return None
    
    def get_current_price(self, ticker: str) -> Optional[Decimal]:
        """
        Get the current price of a stock.
        
        Uses fast_info for quick access to current price data.
        
        Args:
            ticker: Stock ticker symbol
            
        Returns:
            Current price as a Decimal, or None if unavailable
        """
        try:
            stock = yf.Ticker(ticker)
            
            # Try fast_info first (faster)
            try:
                price = stock.fast_info.get('lastPrice')
                if price:
                    return Decimal(str(round(price, 4)))
            except Exception:
                pass
            
            # Fallback to history
            hist = stock.history(period='1d')
            if not hist.empty:
                return Decimal(str(round(hist['Close'].iloc[-1], 4)))
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching current price for {ticker}: {e}")
            return None
    
    def get_prices_for_recommendation(
        self, 
        ticker: str, 
        recommendation_date: datetime
    ) -> Dict[str, Optional[Decimal]]:
        """
        Get all relevant prices for a stock recommendation.
        
        Returns prices at recommendation time, 1 month later, 1 year later,
        and current price.
        
        Args:
            ticker: Stock ticker symbol
            recommendation_date: When the stock was recommended
            
        Returns:
            Dictionary with price_at_recommendation, price_1mo, price_1yr, 
            and price_current
        """
        now = datetime.utcnow()
        one_month_later = recommendation_date + timedelta(days=30)
        one_year_later = recommendation_date + timedelta(days=365)
        
        result = {
            'price_at_recommendation': self.get_price_at_date(ticker, recommendation_date),
            'price_1mo': None,
            'price_1yr': None,
            'price_current': self.get_current_price(ticker),
        }
        
        # Only fetch historical prices if enough time has passed
        if one_month_later <= now:
            result['price_1mo'] = self.get_price_at_date(ticker, one_month_later)
        
        if one_year_later <= now:
            result['price_1yr'] = self.get_price_at_date(ticker, one_year_later)
        
        return result
    
    def calculate_return(
        self, 
        initial_price: Optional[Decimal], 
        current_price: Optional[Decimal]
    ) -> Optional[Decimal]:
        """
        Calculate percentage return.
        
        Args:
            initial_price: The starting price
            current_price: The ending price
            
        Returns:
            Percentage return as a Decimal (e.g., 10.5 for 10.5%), or None
        """
        if initial_price is None or current_price is None or initial_price == 0:
            return None
        
        return_pct = ((current_price - initial_price) / initial_price) * 100
        return Decimal(str(round(return_pct, 2)))
    
    def batch_get_current_prices(self, tickers: list[str]) -> Dict[str, Optional[Decimal]]:
        """
        Get current prices for multiple tickers efficiently.
        
        Uses yfinance's batch download capability for better performance.
        
        Args:
            tickers: List of ticker symbols
            
        Returns:
            Dictionary mapping ticker to current price
        """
        if not tickers:
            return {}
        
        try:
            # Download all tickers at once
            data = yf.download(
                tickers, 
                period='1d', 
                group_by='ticker',
                progress=False,
                threads=True
            )
            
            results = {}
            for ticker in tickers:
                try:
                    if len(tickers) == 1:
                        price = data['Close'].iloc[-1] if not data.empty else None
                    else:
                        price = data[ticker]['Close'].iloc[-1] if ticker in data.columns.get_level_values(0) else None
                    
                    results[ticker] = Decimal(str(round(price, 4))) if price else None
                except Exception:
                    results[ticker] = None
            
            return results
            
        except Exception as e:
            logger.error(f"Error batch fetching prices: {e}")
            # Fallback to individual fetching
            return {ticker: self.get_current_price(ticker) for ticker in tickers}
    
    def is_valid_ticker(self, ticker: str) -> bool:
        """
        Check if a ticker is valid by attempting to fetch its price.
        
        This is our implicit validation - if yfinance can find it, it's valid.
        
        Args:
            ticker: Stock ticker symbol to validate
            
        Returns:
            True if the ticker is valid and has price data
        """
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period='5d')
            return not hist.empty
        except Exception:
            return False


# Module-level singleton for convenience
_fetcher: Optional[PriceFetcher] = None


def get_price_fetcher() -> PriceFetcher:
    """Get the global PriceFetcher instance."""
    global _fetcher
    if _fetcher is None:
        _fetcher = PriceFetcher()
    return _fetcher
