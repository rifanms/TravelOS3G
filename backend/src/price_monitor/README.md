# Price Monitoring Service

## Overview

The Price Monitoring Service is a background service that monitors flight and hotel prices for:
1. **Price Drops**: Detects when prices drop by more than 15% from the previous price
2. **Error Fares**: Detects prices that are more than 50% below the historical average
3. **Real-time Notifications**: Sends console alerts (expandable to other channels)

## Architecture

```
src/price_monitor/
├── __init__.py            # Package initialization
├── monitor.py              # Main monitoring service
├── detector.py             # Price drop & error fare detection
├── notifier.py            # Notification system
└── scheduler.py           # Background task scheduler
```

## Features

### 1. Price Detector
- Detects price drops above a configurable threshold (default 15%)
- Detects error fares below a configurable threshold (default 50%)
- Comprehensive price analysis combining both detection methods

### 2. Notifier
- Console alerts with color coding (yellow for normal, red for high priority)
- Notification history tracking
- Expandable to other notification channels (email, push, etc.)

### 3. Background Scheduler
- Asynchronous execution using asyncio
- Cenfigurable intervals (default 6 hours)
- Error handling that keeps the service running

### 4. Price Monitor
- Watch list management
- Integration with database DAL
- Single item or bulk price checks
- Automatic background monitoring

## Usage

### Basic Example

```python
import asyncio
from src.database.connection import DatabaseConnection
from src.database.encryption import EncryptionManager
from src.database.dal import DataAccessLayer
from src.price_monitor.monitor import PriceMonitor

async def main():
    # Initialize database
    db = DatabaseConnection(db_path="data/travelos.db")
    enc = EncryptionManager()
    dal = DataAccessLayer(db, enc)
    
    # Create monitor
    monitor = PriceMonitor(dal)
    
    # Add items to watch list
    monitor.add_to_watch_list(
        item_id="NYC-LAX-2025-01-15",
        item_type="flight",
        details={"origin": "NYC", "destination": "LAX"}
    )
    
    # Start monitoring (checks every 6 hours)
    await monitor.start_monitoring(interval_hours=6.0)
    
    # Keep running...
    await asyncio.sleep(3600)  # 1 hour
    
    # Stop monitoring
    await monitor.stop_monitoring()

if __name__ == "__main__":
    asyncio.run(main())
```

### Manual Price Check
```python
# Check a single item
analysis = await monitor.check_price("item_id")

# Check all items in watch list
results = await monitor.check_all_prices()
```

### Watch List Management
```python
# Add item
monitor.add_to_watch_list("item_id", "flight", details={...})

# Remove item
monitor.remove_from_watch_list("item_id")

# Get watch list
watch_list = monitor.get_watch_list()
```

## Configuration

```python
# Custom thresholds
monitor = PriceMonitor(
    dal,
    price_drop_threshold=20.0,  # 20% drop to alert
    error_fare_threshold=60.0   # 60% below average to alert
)

# Custom interval
await monitor.start_monitoring(interval_hours=3.0)  # Check every 3 hours
```

## Testing

Run the test suite:

```bash
pytest tests/test_price_monitor.py -v
```

Run the example demo:

```bash
python example_price_monitor.py
```

## Integration

The price monitor integrates with:
- **Database DAL**: Stores and retrieves price history
- **Scraper Orchestrator**: Fetches fresh prices from OTAs
- **Price History Table**: Stores historical price data for trend analysis

## Future Enhancements

- Email notifications
- Push notifications
- Web dashboard for watch list management
- Advanced anomaly detection using machine learning
- Price prediction and best time to buy recommendations
