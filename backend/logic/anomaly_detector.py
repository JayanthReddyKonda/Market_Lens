"""
MarketLens Anomaly Detector Module
==================================
BULLETPROOF Z-score based anomaly detection for market price movements.
Handles all edge cases: empty data, NaN, rate limits, missing tickers.
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple, Union
import logging

logger = logging.getLogger(__name__)


@dataclass
class AnomalyResult:
    """Data class representing an anomaly detection result."""
    ticker: str
    current_price: float
    z_score: float
    is_anomaly: bool
    rolling_mean: float
    rolling_std: float
    price_delta: float
    delta_percent: float
    timestamp: datetime
    direction: str  # 'UP' or 'DOWN'

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization - STANDARDIZED KEYS."""
        return {
            "ticker": self.ticker,
            "price": round(self.current_price, 2),  # Standardized key
            "z_score": round(self.z_score, 4),
            "is_anomaly": self.is_anomaly,
            "rolling_mean": round(self.rolling_mean, 2),
            "rolling_std": round(self.rolling_std, 4),
            "price_delta": round(self.price_delta, 2),
            "delta_percent": round(self.delta_percent, 2),
            "timestamp": self.timestamp.isoformat(),
            "direction": self.direction,
            # Legacy alias for backward compatibility
            "current_price": round(self.current_price, 2),
        }


def safe_float(value, default: float = 0.0) -> float:
    """Safely convert any value to float, handling NaN/None/Inf."""
    if value is None:
        return default
    try:
        result = float(value)
        if np.isnan(result) or np.isinf(result):
            return default
        return result
    except (ValueError, TypeError):
        return default


def validate_price_series(prices: Union[pd.Series, list, None]) -> Optional[pd.Series]:
    """
    Validate and clean a price series.
    
    Args:
        prices: Raw price data
        
    Returns:
        Clean pd.Series or None if invalid
    """
    if prices is None:
        return None
    
    # Convert to Series if needed
    if isinstance(prices, list):
        if len(prices) == 0:
            return None
        prices = pd.Series(prices)
    
    if not isinstance(prices, pd.Series):
        return None
    
    if prices.empty:
        return None
    
    # Remove NaN and Inf values
    prices = prices.replace([np.inf, -np.inf], np.nan).dropna()
    
    if prices.empty or len(prices) < 2:
        return None
    
    # Ensure all values are numeric
    prices = pd.to_numeric(prices, errors='coerce').dropna()
    
    if prices.empty:
        return None
    
    return prices


class AnomalyDetector:
    """
    BULLETPROOF Z-Score based anomaly detector for financial time series.
    
    Handles:
    - Empty/None data
    - NaN/Inf values
    - Insufficient data points
    - Zero standard deviation
    - Rate-limited/missing tickers
    
    Trigger condition: |Current_Price - μ| / σ > threshold (default: 2.5)
    """
    
    DEFAULT_WINDOW = 30  # 30-day rolling window
    DEFAULT_THRESHOLD = 2.5  # Z-score threshold for anomaly
    MIN_DATA_POINTS = 5  # Minimum observations required (reduced for resilience)
    MAX_Z_SCORE = 10.0  # Cap extreme Z-scores
    
    def __init__(
        self,
        window: int = DEFAULT_WINDOW,
        threshold: float = DEFAULT_THRESHOLD
    ):
        """
        Initialize the anomaly detector.
        
        Args:
            window: Rolling window size in days (default: 30)
            threshold: Z-score threshold for triggering anomaly (default: 2.5)
        """
        self.window = max(5, window)  # Minimum 5 days
        self.threshold = max(1.0, threshold)  # Minimum threshold of 1.0
        logger.info(
            f"AnomalyDetector initialized: window={self.window}, threshold={self.threshold}"
        )
    
    def calculate_z_score(
        self,
        current_price: float,
        rolling_mean: float,
        rolling_std: float
    ) -> float:
        """
        Calculate Z-score for a given price with full safety checks.
        
        Z = (X - μ) / σ
        
        Args:
            current_price: Current market price
            rolling_mean: Rolling mean (μ)
            rolling_std: Rolling standard deviation (σ)
            
        Returns:
            Z-score value (capped at ±MAX_Z_SCORE)
        """
        # Validate inputs
        current_price = safe_float(current_price)
        rolling_mean = safe_float(rolling_mean)
        rolling_std = safe_float(rolling_std)
        
        # Handle edge cases
        if rolling_std <= 0.0001:  # Near-zero std
            # If price equals mean, no anomaly
            if abs(current_price - rolling_mean) < 0.01:
                return 0.0
            # Otherwise, use a small std to detect obvious anomalies
            rolling_std = abs(rolling_mean) * 0.01 if rolling_mean != 0 else 1.0
        
        if rolling_mean == 0:
            return 0.0
        
        z_score = (current_price - rolling_mean) / rolling_std
        
        # Cap extreme values
        z_score = max(-self.MAX_Z_SCORE, min(self.MAX_Z_SCORE, z_score))
        
        return z_score
    
    def compute_rolling_statistics(
        self,
        prices: pd.Series
    ) -> Tuple[float, float]:
        """
        Compute rolling mean and standard deviation with safety checks.
        
        Args:
            prices: Pandas Series of historical prices
            
        Returns:
            Tuple of (rolling_mean, rolling_std) - never returns NaN
        """
        # Validate input
        prices = validate_price_series(prices)
        if prices is None:
            logger.warning("Invalid price series for statistics")
            return 0.0, 0.0
        
        if len(prices) < self.MIN_DATA_POINTS:
            logger.warning(
                f"Insufficient data points: {len(prices)} < {self.MIN_DATA_POINTS}"
            )
            # Still try to compute with available data
            if len(prices) < 2:
                return safe_float(prices.iloc[-1] if len(prices) > 0 else 0), 0.0
        
        # Use last 'window' days for rolling statistics
        window_size = min(self.window, len(prices))
        window_data = prices.tail(window_size)
        
        rolling_mean = safe_float(window_data.mean())
        rolling_std = safe_float(window_data.std(ddof=1))
        
        # If std is 0 or NaN, use a percentage of mean
        if rolling_std <= 0.0001 and rolling_mean > 0:
            rolling_std = rolling_mean * 0.02  # 2% as minimum volatility
        
        return rolling_mean, rolling_std
    
    def detect(
        self,
        ticker: str,
        prices: Union[pd.Series, list, None],
        current_price: Optional[float] = None
    ) -> Optional[AnomalyResult]:
        """
        Detect anomaly in price movement - BULLETPROOF.
        
        Args:
            ticker: Stock ticker symbol
            prices: Historical price series (Close prices)
            current_price: Current price (if None, uses last price in series)
            
        Returns:
            AnomalyResult (always returns result, never None for valid ticker)
        """
        # Normalize ticker
        ticker = str(ticker).strip().upper() if ticker else "UNKNOWN"
        
        # Validate prices
        prices = validate_price_series(prices)
        
        if prices is None or len(prices) == 0:
            logger.warning(f"No valid price data for {ticker}")
            # Return a non-anomaly result instead of None
            return AnomalyResult(
                ticker=ticker,
                current_price=safe_float(current_price, 0.0),
                z_score=0.0,
                is_anomaly=False,
                rolling_mean=0.0,
                rolling_std=0.0,
                price_delta=0.0,
                delta_percent=0.0,
                timestamp=datetime.utcnow(),
                direction="NEUTRAL"
            )
        
        # Use provided current price or last price in series
        if current_price is None:
            current_price = safe_float(prices.iloc[-1])
        else:
            current_price = safe_float(current_price)
        
        # Compute rolling statistics (excluding current price for baseline)
        if len(prices) > 1:
            historical_prices = prices.iloc[:-1]
        else:
            historical_prices = prices
        
        rolling_mean, rolling_std = self.compute_rolling_statistics(historical_prices)
        
        # Handle case where statistics couldn't be computed
        if rolling_mean == 0 and rolling_std == 0:
            rolling_mean = current_price  # Use current price as baseline
            rolling_std = current_price * 0.02 if current_price > 0 else 1.0
        
        # Calculate Z-score
        z_score = self.calculate_z_score(current_price, rolling_mean, rolling_std)
        
        # Determine if anomaly
        is_anomaly = abs(z_score) > self.threshold
        
        # Calculate price delta safely
        price_delta = current_price - rolling_mean
        delta_percent = (price_delta / rolling_mean * 100) if rolling_mean != 0 else 0.0
        
        # Cap delta_percent to reasonable bounds
        delta_percent = max(-100.0, min(100.0, delta_percent))
        
        # Determine direction
        if z_score > 0.1:
            direction = "UP"
        elif z_score < -0.1:
            direction = "DOWN"
        else:
            direction = "NEUTRAL"
        
        result = AnomalyResult(
            ticker=ticker,
            current_price=current_price,
            z_score=z_score,
            is_anomaly=is_anomaly,
            rolling_mean=rolling_mean,
            rolling_std=rolling_std,
            price_delta=price_delta,
            delta_percent=delta_percent,
            timestamp=datetime.utcnow(),
            direction=direction
        )
        
        if is_anomaly:
            logger.info(
                f"ANOMALY DETECTED: {ticker} Z={z_score:.2f} "
                f"Price={current_price:.2f} μ={rolling_mean:.2f} σ={rolling_std:.2f}"
            )
        
        return result
    
    def batch_detect(
        self,
        price_data: dict[str, Union[pd.Series, list]]
    ) -> list[AnomalyResult]:
        """
        Batch detection for multiple tickers - NEVER CRASHES.
        
        Args:
            price_data: Dictionary mapping ticker -> price series
            
        Returns:
            List of AnomalyResult for detected anomalies only
        """
        if not price_data:
            logger.warning("Empty price_data dict passed to batch_detect")
            return []
        
        anomalies = []
        processed = 0
        errors = 0
        
        for ticker, prices in price_data.items():
            try:
                result = self.detect(ticker, prices)
                processed += 1
                
                if result and result.is_anomaly:
                    anomalies.append(result)
                    
            except Exception as e:
                errors += 1
                logger.error(f"Error processing {ticker}: {e}", exc_info=True)
                continue
        
        # Log summary
        logger.info(
            f"Batch detect: {processed} processed, {errors} errors, "
            f"{len(anomalies)} anomalies found"
        )
        
        # Sort by absolute Z-score (most significant first)
        if anomalies:
            anomalies.sort(key=lambda x: abs(x.z_score), reverse=True)
        
        return anomalies


class AdaptiveAnomalyDetector(AnomalyDetector):
    """
    Extended anomaly detector with adaptive thresholding.
    
    Adjusts threshold based on market volatility regime.
    """
    
    VOLATILITY_WINDOW = 60  # Days for volatility regime calculation
    HIGH_VOL_MULTIPLIER = 1.2
    LOW_VOL_MULTIPLIER = 0.8
    
    def __init__(
        self,
        window: int = AnomalyDetector.DEFAULT_WINDOW,
        base_threshold: float = AnomalyDetector.DEFAULT_THRESHOLD
    ):
        super().__init__(window, base_threshold)
        self.base_threshold = base_threshold
    
    def calculate_volatility_regime(self, prices: pd.Series) -> str:
        """
        Determine current volatility regime - SAFE.
        
        Args:
            prices: Historical price series
            
        Returns:
            Regime classification: 'HIGH', 'NORMAL', or 'LOW'
        """
        prices = validate_price_series(prices)
        if prices is None or len(prices) < self.VOLATILITY_WINDOW:
            return "NORMAL"
        
        try:
            # Calculate rolling volatility
            returns = prices.pct_change().dropna()
            if len(returns) < self.window:
                return "NORMAL"
            
            current_vol = safe_float(returns.tail(self.window).std())
            historical_vol = safe_float(returns.tail(self.VOLATILITY_WINDOW).std())
            
            if historical_vol <= 0:
                return "NORMAL"
            
            vol_ratio = current_vol / historical_vol
            
            if vol_ratio > 1.5:
                return "HIGH"
            elif vol_ratio < 0.5:
                return "LOW"
            else:
                return "NORMAL"
                
        except Exception as e:
            logger.warning(f"Volatility regime calc error: {e}")
            return "NORMAL"
    
    def get_adaptive_threshold(self, prices: pd.Series) -> float:
        """
        Get threshold adjusted for current volatility regime.
        
        Args:
            prices: Historical price series
            
        Returns:
            Adjusted threshold value
        """
        regime = self.calculate_volatility_regime(prices)
        
        if regime == "HIGH":
            # Higher threshold during high volatility (fewer false positives)
            return self.base_threshold * self.HIGH_VOL_MULTIPLIER
        elif regime == "LOW":
            # Lower threshold during low volatility (more sensitive)
            return self.base_threshold * self.LOW_VOL_MULTIPLIER
        else:
            return self.base_threshold
    
    def detect(
        self,
        ticker: str,
        prices: pd.Series,
        current_price: Optional[float] = None
    ) -> Optional[AnomalyResult]:
        """Override detect with adaptive thresholding - SAFE."""
        # Temporarily adjust threshold
        original_threshold = self.threshold
        
        try:
            validated_prices = validate_price_series(prices)
            if validated_prices is not None:
                self.threshold = self.get_adaptive_threshold(validated_prices)
            
            result = super().detect(ticker, prices, current_price)
            return result
            
        except Exception as e:
            logger.error(f"Adaptive detect error for {ticker}: {e}")
            # Fall back to parent class
            self.threshold = original_threshold
            return super().detect(ticker, prices, current_price)
            
        finally:
            # Restore original threshold
            self.threshold = original_threshold
