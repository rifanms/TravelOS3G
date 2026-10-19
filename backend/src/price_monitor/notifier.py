from typing import Dict, List
from datetime import datetime
import json


class Notifier:
    """Notification system for price alerts.
    
    Currently uses console alerts, expandable to other channels.
    """
    
    def __init__(self):
        self.notification_history = []
    
    def send_alert(self, alert: Dict) -> None:
        """Send a price alert.
        
        Args:
            alert: Alert dictionary from detector
        """
        alert_type = alert.get('alert_type', 'unknown')
        priority = alert.get('priority', 'normal')
        
        # Format alert message
        if alert_type == 'price_drop':
            message = self._format_price_drop_alert(alert)
        elif alert_type == 'error_fare':
            message = self._format_error_fare_alert(alert)
        else:
            message = f"Unknown alert type: {json.dumps(alert)}"
        
        # Send to console
        self._console_alert(message, priority)
        
        # Store in history
        self.notification_history.append({
            'message': message,
            'alert': alert,
            'sent_at': datetime.now().isoformat()
        })
    
    def _format_price_drop_alert(self, alert: Dict) -> str:
        """Format price drop alert message."""
        drop_pct = alert.get('drop_percentage', 0)
        prev_price = alert.get('previous_price', 0)
        curr_price = alert.get('current_price', 0)
        
        return (f"PRICE DROP ALERT\n"
                f"Dropped by {drop_pct:.2f}% \n"
                f"Previous: ${prev_price:.2f} -> Current: ${curr_price:.2f}\n"
                f"Time: {alert.get('timestamp', 'N/A')}")
    
    def _format_error_fare_alert(self, alert: Dict) -> str:
        """Format error fare alert message."""
        below_pct = alert.get('below_percentage', 0)
        avg_price = alert.get('historical_average', 0)
        curr_price = alert.get('current_price', 0)
        
        return (f"ERROR FARE DETECTED! (HIGH PRIORITY)\n"
                f"Price is {below_pct:.2f}% below historical average\n"
                f"Average: ${avg_price:.2f} -> Current: ${curr_price:.2f}\n"
                f"Time: {alert.get('timestamp', 'N/A')}")
    
    def _console_alert(self, message: str, priority: str = 'normal') -> None:
        """Print alert to console."""
        separator = "======================================"
        
        if priority == 'high':
            print(f"\n\n\033[1;91m{separator}\033[0m")
            print(f"\033[1;91m{message}\033[0m")
            print(f"\033[1;91m{separator}\033[0m\n\n")
        else:
            print(f"\n\n\033[1;93m{separator}\033[0m")
            print(f"\033[1;93m{message}\033[0m")
            print(f"\033[1;93m{separator}\033[0m\n\n")
    
    def get_history(self, limit: int = 10) -> List[Dict]:
        """Get notification history.
        
        Args:
            limit: Number of recent notifications to return
            
        Returns:
            List of recent notifications
        """
        return self.notification_history[-limit:]
