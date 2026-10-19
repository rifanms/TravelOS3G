import pytest
import asyncio
from datetime import datetime
import json

from src.price_monitor.detector import PriceDetector
from src.price_monitor.notifier import Notifier
from src.price_monitor.scheduler import BackgroundScheduler


class TestPriceDetector:
    """Test price detector functionality."""
    
    def test_detect_price_drop(self):
        """Test price drop detection."""
        detector = PriceDetector(price_drop_threshold=15.0)
        
        # Test significant drop (20% drop)
        alert = detector.detect_price_drop(80.0, 100.0)
        assert alert is not None
        assert alert['alert_type'] == 'price_drop'
        assert alert['drop_percentage'] == 20.0
        
        # Test insignificant drop (10% drop)
        alert = detector.detect_price_drop(90.0, 100.0)
        assert alert is None
        
        # Test price increase (should not alert)
        alert = detector.detect_price_drop(110.0, 100.0)
        assert alert is None
    
    def test_detect_error_fare(self):
        """Test error fare detection."""
        detector = PriceDetector(error_fare_threshold=50.0)
        
        # Test error fare (60% below average)
        alert = detector.detect_error_fare(40.0, 100.0)
        assert alert is not None
        assert alert['alert_type'] == 'error_fare'
        assert alert['priority'] == 'high'
        assert alert['below_percentage'] == 60.0
        
        # Test normal price (30% below average)
        alert = detector.detect_error_fare(70.0, 100.0)
        assert alert is None
    
    def test_analyze_price(self):
        """Test comprehensive price analysis."""
        detector = PriceDetector(price_drop_threshold=15.0, error_fare_threshold=50.0)
        
        # Test with both alerts
        analysis = detector.analyze_price(40.0, 100.0, 100.0)
        assert analysis['has_alerts'] == True
        assert len(analysis['alerts']) == 2  # Both drop and error fare
        
        # Test with no alerts
        analysis = detector.analyze_price(95.0, 100.0, 100.0)
        assert analysis['has_alerts'] == False
        assert len(analysis['alerts']) == 0
        
        # Test with only price drop
        analysis = detector.analyze_price(80.0, 100.0, None)
        assert analysis['has_alerts'] == True
        assert len(analysis['alerts']) == 1
        assert analysis['alerts'][0]['alert_type'] == 'price_drop'
    
    def test_custom_thresholds(self):
        """Test custom threshold configuration."""
        detector = PriceDetector(price_drop_threshold=25.0, error_fare_threshold=60.0)
        
        # 20% drop should not alert (threshold = 25%)
        alert = detector.detect_price_drop(80.0, 100.0)
        assert alert is None
        
        # 55% below should not alert (threshold = 60%)
        alert = detector.detect_error_fare(45.0, 100.0)
        assert alert is None


class TestNotifier:
    """Test notifier functionality."""
    
    def test_send_price_drop_alert(self, capsys):
        """Test sending price drop alert."""
        notifier = Notifier()
        
        alert = {
            'alert_type': 'price_drop',
            'current_price': 80.0,
            'previous_price': 100.0,
            'drop_percentage': 20.0,
            'timestamp': datetime.now().isoformat()
        }
        
        notifier.send_alert(alert)
        
        # Verify alert was stored in history
        history = notifier.get_history()
        assert len(history) == 1
        assert history[0]['alert']['alert_type'] == 'price_drop'
    
    def test_send_error_fare_alert(self, capsys):
        """Test sending error fare alert."""
        notifier = Notifier()
        
        alert = {
            'alert_type': 'error_fare',
            'priority': 'high',
            'current_price': 40.0,
            'historical_average': 100.0,
            'below_percentage': 60.0,
            'timestamp': datetime.now().isoformat()
        }
        
        notifier.send_alert(alert)
        
        # Verify alert was stored in history
        history = notifier.get_history()
        assert len(history) == 1
        assert history[0]['alert']['priority'] == 'high'
    
    def test_notification_history(self):
        """Test notification history tracking."""
        notifier = Notifier()
        
        # Send multiple alerts
        for i in range(5):
            alert = {
                'alert_type': 'price_drop',
                'current_price': 80.0 - i * 5,
                'previous_price': 100.0,
                'drop_percentage': 20.0 + i * 5,
                'timestamp': datetime.now().isoformat()
            }
            notifier.send_alert(alert)
        
        # Get history
        full_history = notifier.get_history()
        assert len(full_history) == 5
        
        # Get limited history
        limited_history = notifier.get_history(3)
        assert len(limited_history) == 3


class TestBackgroundScheduler:
    """Test background scheduler functionality."""
    
    @pytest.mark.asyncio
    async def test_scheduler_start_stop(self):
        """Test starting and stopping scheduler."""
        scheduler = BackgroundScheduler()
        
        async def dummy_callback():
            await asyncio.sleep(0.1)
        
        # Should not be running initially
        assert not scheduler.is_running()
        
        # Start scheduler
        await scheduler.start(dummy_callback, interval_seconds=0.5)
        assert scheduler.is_running()
        
        # Wait a bit
        await asyncio.sleep(0.2)
        
        # Stop scheduler
        await scheduler.stop()
        assert not scheduler.is_running()
    
    @pytest.mark.asyncio
    async def test_scheduler_execution(self):
        """Test that scheduler executes callback."""
        scheduler = BackgroundScheduler()
        execution_count = [0]
        
        async def counter_callback():
            execution_count[0] += 1
        
        await scheduler.start(counter_callback, interval_seconds=0.2)
        
        # Wait for at least two executions
        await asyncio.sleep(0.6)
        
        await scheduler.stop()
        
        # Should have executed at least 2 times
        assert execution_count[0] >= 2
    
    @pytest.mark.asyncio
    async def test_scheduler_error_handling(self):
        """Test that scheduler continues after errors."""
        scheduler = BackgroundScheduler()
        execution_count = [0]
        
        async def failing_callback():
            execution_count[0] += 1
            if execution_count[0] == 1:
                raise Exception("Test error")
        
        await scheduler.start(failing_callback, interval_seconds=0.2)
        
        # Wait for multiple executions
        await asyncio.sleep(0.6)
        
        await scheduler.stop()
        
        # Should continue executing after error
        assert execution_count[0] >= 2
