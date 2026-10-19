"""
Example usage of Price Monitoring Service

This demonstrates how to use the price monitoring service to detect
price drops and error fares for flights and hotels.
"""
import asyncio
import sys
import os

# Add parent directory to path to import modules
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.database.connection import DatabaseConnection
from src.database.encryption import EncryptionManager
from src.database.dal import DataAccessLayer
from src.price_monitor.monitor import PriceMonitor


async def main():
    """Main example demonstration."""
    print("==== Price Monitor Service Demo ====\n")
    
    # Initialize database
    print("Initializing database...")
    db = DatabaseConnection(db_path="data/travelos.db")
    enc = EncryptionManager()
    dal = DataAccessLayer(db, enc)
    
    # Create price monitor instance
    print("Creating price monitor...")
    monitor = PriceMonitor(dal, price_drop_threshold=15.0, error_fare_threshold=50.0)
    
    # Add some items to watch list
    print("\nAdding items to watch list...")
    monitor.add_to_watch_list(
        item_id="NYC-LAX-2025-01-15",
        item_type="flight",
        details={
            "origin": "NYC",
            "destination": "LAX",
            "date": "2025-01-15",
            "airline": "Aan\n"        }
    )
    
    monitor.add_to_watch_list(
        item_id="Hotel-Paris-Ritz",
        item_type="hotel",
        details={
            "location": "Paris",
            "name": "Ritz Paris",
            "checkin": "2025-01-20",
            "checkout": "2025-01-25"
        }
    )
    
    # Simulate price data in history
    print("\nSimulating price history...")
    dal.add_price_history("NYCLAX-2025-01-15", 500.0)
    dal.add_price_history("NYC-LAX-2025-01-15", 480.0)
    dal.add_price_history("NYC-LAX-2025-01-15", 490.0)
    dal.add_price_history("NYCLAX-2025-01-15", 400.0)  # Significant drop
    
    dal.add_price_history("Hotel-Paris-Ritz", 800.0)
    dal.add_price_history("Hotel-Paris-Ritz", 820.0)
    dal.add_price_history("Hotel-Paris-Ritz", 350.0)  # Error fare
    
    # Check prices
    print("\nChecking prices for all items...")
    results = await monitor.check_all_prices()
    
    # Print results
    print(f"\nFound {len(results)} items with alerts")
    for result in results:
        print(f"\nItem: {result['item_id']}")
        print(f"Current Price: ${result['current_price']}")
        print(f"Alerts: {len(result['alerts'])}")
        for alert in result['alerts']:
            print(f"  - {alert['alert_type']}")
    
    # Demo background monitoring (short duration)
    print("\n\nStarting background monitoring for 3 seconds...")
    await monitor.start_monitoring(interval_hours=1/1200)  # 3 seconds
    
    # Wait a bit to see it run
    await asyncio.sleep(4)
    
    await monitor.stop_monitoring()
    print("\n\nDemo completed!")


if __name__ == "__main__":
    asyncio.run(main())
