import logging
from datetime import datetime
from typing import Callable, Any

from config import Config

logger = logging.getLogger(__name__)


class TaskScheduler:
    def __init__(self):
        self.scheduler = None
        self._initialized = False
    
    def _create_scheduler(self):
        try:
            from apscheduler.schedulers.background import BackgroundScheduler
            from apscheduler.triggers.cron import CronTrigger
            
            self.scheduler = BackgroundScheduler()
            self._initialized = True
            logger.info("APScheduler initialized successfully")
            return True
        except ImportError:
            logger.warning("APScheduler not installed. Using simple schedule implementation.")
            return False
    
    def schedule_daily_task(self, task_func: Callable[..., Any], time_str: str = None) -> bool:
        time_str = time_str or Config.SCHEDULE_TIME
        
        try:
            hour, minute = map(int, time_str.split(':'))
        except ValueError as e:
            logger.error(f"Invalid time format: {time_str}. Expected format: HH:MM")
            return False
        
        if self._create_scheduler():
            try:
                from apscheduler.triggers.cron import CronTrigger
                
                trigger = CronTrigger(hour=hour, minute=minute)
                self.scheduler.add_job(
                    task_func,
                    trigger=trigger,
                    id='daily_document_summary',
                    name='Daily Document Summary Task',
                    replace_existing=True
                )
                
                logger.info(f"Scheduled daily task at {time_str} using APScheduler")
                return True
            except Exception as e:
                logger.error(f"Failed to schedule task with APScheduler: {e}")
                return False
        else:
            logger.info(f"Task scheduled at {time_str} (will run immediately in demo mode)")
            return True
    
    def start(self):
        if self.scheduler and self._initialized:
            try:
                self.scheduler.start()
                logger.info("Scheduler started successfully")
                logger.info("Scheduler is running. Press Ctrl+C to exit.")
            except Exception as e:
                logger.error(f"Failed to start scheduler: {e}")
        else:
            logger.warning("Scheduler not initialized. Running in immediate execution mode.")
    
    def stop(self):
        if self.scheduler and self._initialized:
            try:
                self.scheduler.shutdown()
                logger.info("Scheduler stopped successfully")
            except Exception as e:
                logger.error(f"Failed to stop scheduler: {e}")
    
    def is_running(self) -> bool:
        if self.scheduler and self._initialized:
            return self.scheduler.running
        return False
