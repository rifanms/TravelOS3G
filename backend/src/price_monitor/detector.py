from typing import Optional, Dict
from datetime import datetime


class PriceDetector:
    """Detects price drops and error fares based on historical data."""
    
    def __init__(self, price_drop_threshold: float = 15.0, error_fare_threshold: float = 50.0):
        """Initialize detector with configurable thresholds.
        
        Args:
            price_drop_threshold: Percentage drop to trigger alert (default 15%)
            error_fare_threshold: Percentage below average to flag error fare (default 50%)
        """
        self.price_drop_threshold = price_drop_threshold
        self.error_fare_threshold = error_fare_threshold
    
    def detect_price_drop(self, current_price: float, previous_price: float) -> Optional[Dict]:
        """Detect if price dropped significantly.
        
        Args:
            current_price: Current price
            previous_price: Previous price
            
        Returns:
            Alert dict if drop detected, None otherwise
        """
        if previous_price <= 0:
            return None
        
        drop_percentage = ((previous_price - current_price) / previous_price) * 100
        
        if drop_percentage >= self.price_drop_threshold:
            return {
                'alert_type': 'price_drop',
                'current_price': current_price,
                'previous_price': previous_price,
                'drop_percentage': drop_percentage,
                'timestamp': datetime.now().isoformat()
            }
        
        return None
    
    def detect_error_fare(self, current_price: float, historical_average: float) -> Optional[Dict]:
        """Detect if price is significantly below historical average (error fare).
        
        Args:
            current_price: Current price
            historical_average: Historical average price
            
        Returns:
            Alert dict if error fare detected, None otherwise
        """
        if historical_average <= 0:
            return None
        
        below_percentage = ((historical_average - current_price) / historical_average) * 100
        
        if below_percentage >= self.error_fare_threshold:
            return {
                'alert_type': 'error_fare',
                'priority': 'high',
                'current_price': current_price,
                'historical_average': historical_average,
                'below_percentage': below_percentage,
                'timestamp': datetime.now().isoformat()
            }
        
        return None
    
    def analyze_price(self, current_price: float, previous_price: Optional[float], 
                         historical_average: Optional[float]) -> Dict:
        """Comprehensive price analysis combining drop and error fare detection.
        
        Args:
            current_price: Current price
            previous_price: Most recent previous price (optional)
            historical_average: Historical average price (optional)
            
        Returns:
            Analysis dict with all detected alerts
        """
        alerts = []
        
        # Check for price drop
        if previous_price is not None:
            drop_alert = self.detect_price_drop(current_price, previous_price)
            if drop_alert:
                alerts.append(drop_alert)
        
        # Check for error fare
        if historical_average is not None:
            error_alert = self.detect_error_fare(current_price, historical_average)
            if error_alert:
                alerts.append(error_alert)
        
        return {
            'current_price': current_price,
            'alerts': alerts,
            'has_alerts': len(alerts) > 0,
            'timestamp': datetime.now().isoformat()
        }
