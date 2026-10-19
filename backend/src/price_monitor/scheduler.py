import asyncio
from typing import Callable, Optional
from datetime import datetime


class BackgroundScheduler:
    """Background task scheduler using asyncio.
    
    Runs tasks at configurable intervals without blocking.
    """
    
    def __init__(self):
        self.running = False
        self.task = None
        self.interval_seconds = 0
        self.callback = None
    
    async def start(self, callback: Callable, interval_seconds: float) -> None:
        """Start the background scheduler.
        
        Args:
            callback: Async function to call periodically
            interval_seconds: Interval between executions in seconds
        """
        if self.running:
            print("Scheduler is already running")
            return
        
        self.callback = callback
        self.interval_seconds = interval_seconds
        self.running = True
        
        print(f"Scheduler started with {interval_seconds} second interval")
        self.task = asyncio.create_task(self._run_loop())
    
    async def stop(self) -> None:
        """Stop the background scheduler."""
        if not self.running:
            print("Scheduler is not running")
            return
        
        self.running = False
        
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        
        print("Scheduler stopped")
    
    async def _run_loop(self) -> None:
        """Internal loop that runs the callback periodically."""
        while self.running:
            try:
                start_time = datetime.now()
                print(f"\n[{start_time.isoformat()}] Executing scheduled task...")
                
                # Execute callback
                await self.callback()
                
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                print(f"[{end_time.isoformat()}] Task completed in {duration:.2f} seconds")
                
                # Wait for next interval
                await asyncio.sleep(self.interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in scheduled task: {e}")
                # Continue running even if task fails
                await asyncio.sleep(self.interval_seconds)
    
    def is_running(self) -> bool:
        """Check if scheduler is running."""
        return self.running
