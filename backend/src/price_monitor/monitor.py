import asyncio
from typing import List, Dict, Optional
from datetime import datetime
import json

from ..database.dal import DataAccessLayer
from .detector import PriceDetector
from .notifier import Notifier
from .scheduler import BackgroundScheduler


class PriceMonitor:
    """Main price monitoring service.
    
    Monitors flights and hotels for price drops and error fares.
    """
    
    def __init__(self, dal: DataAccessLayer, 
                 price_drop_threshold: float = 15.0, 
                 error_fare_threshold: float = 50.0):
        """Initialize price monitor.
        
        Args:
            dal: Data access layer instance
            price_drop_threshold: Percentage drop to trigger alert (default 15%)
            error_fare_threshold: Percentage below average to flag error fare (default 50%)
        """
        self.dal = dal
        self.detector = PriceDetector(price_drop_threshold, error_fare_threshold)
        self.notifier = Notifier()
        self.scheduler = BackgroundScheduler()
        self.watch_list = {}  # {item_id: {'type', 'details'}}
    
    def add_to_watch_list(self, item_id: str, item_type: str, details: Dict) -> None:
        """Add an item to the monitor watch list.
        
        Args:
            item_id: Unique identifier for the item
            item_type: 'flight' or 'hotel'
            details: Additional item details (origin, destination, etc.)
        """
        self.watch_list[item_id] = {
            'type': item_type,
            'details': details,
            'added_at': datetime.now().isoformat()
        }
        print(f"Added {item_type} {item_id} to watch list")
    
    def remove_from_watch_list(self, item_id: str) -> bool:
        """Remove an item from the watch list.
        
        Args:
            item_id: Unique identifier for the item
            
        Returns:
            True if removed, False if not found
        """
        if item_id in self.watch_list:
            del self.watch_list[item_id]
            print(f"Removed {item_id} from watch list")
            return True
        return False
    
    def get_watch_list(self) -> Dict:
        """Get current watch list."""
        return self.watch_list
    
    async def check_price(self, item_id: str) -> Optional[Dict]:
        """Check price for a single item and detect anomalies.
        
        Args:
            item_id: Item identifier
            
        Returns:
            Analysis result or None if no data
        """
        # Get price history
        history = self.dal.get_price_history(item_id, days=30)
        
        if len(history) < 2:
            # Not enough data to analyze
            return None
        
        current_price = history[0].price
        previous_price = history[1].price
        
        # Calculate historical average (excluding current)
        if len(history) > 2:
            historical_avg = sum(h.price for h in history[1:]) / (len(history) - 1)
        else:
            historical_avg = previous_price
        
        # Analyze price
        analysis = self.detector.analyze_price(
            current_price, 
            previous_price, 
            historical_avg
        )
        
        # Add item info to analysis
        analysis['item_id'] = item_id
        if item_id in self.watch_list:
            analysis['item_details'] = self.watch_list[item_id]
        
        return analysis
    
    async def check_all_prices(self) -> List[Dict]:
        """Check all items in watch list for price changes.
        
        Returns:
            List of analysis results
        """
        results = []
        
        print(f"\nChecking {len(self.watch_list)} items in watch list...")
        
        for item_id in self.watch_list:
            try:
                analysis = await self.check_price(item_id)
                
                if analysis and analysis.get('has_alerts'):
                    results.append(analysis)
                    
                    # Send notifications for each alert
                    for alert in analysis.get('alerts', []):
                        # Add item context to alert
                        alert['item_id'] = item_id
                        if item_id in self.watch_list:
                            alert['item_details'] = self.watch_list[item_id]
                        
                        self.notifier.send_alert(alert)
                
            except Exception as e:
                print(f"Error checking {item_id}: {e}")
        
        if results:
            print(f"\nFound {len(results)} items with alerts")
        else:
            print("\nNo alerts detected")
        
        return results
    
    async def start_monitoring(self, interval_hours: float = 6.0) -> None:
        """Start background monitoring.
        
        Args:
            interval_hours: Hours between checks (default 6 hours)
        """
        interval_seconds = interval_hours * 3600
        await self.scheduler.start(self.check_all_prices, interval_seconds)
        print(f"Price monitoring started with {interval_hours} hour interval")
    
    async def stop_monitoring(self) -> None:
        """Stop background monitoring."""
        await self.scheduler.stop()
        print("Price monitoring stopped")
    
    def is_monitoring(self) -> bool:
        """Check if monitoring is active."""
        return self.scheduler.is_running()
