"""
Configuration settings for the Taxi Bot.
"""
import os
from typing import List


class Config:
    """Application configuration."""
    
    # Bot settings
    TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
    ADMIN_IDS: List[int] = [int(id.strip()) for id in os.getenv("ADMIN_IDS", "123456789").split(",")]
    
    # Database settings
    DB_PATH: str = os.getenv("DB_PATH", "taxibot.db")
    
    # Parser settings
    DEFAULT_LOCATION: str = "Qizilqosh"
    LOCATIONS_FILE: str = "locations.json"
    
    # Order settings
    ORDER_EXPIRY_MINUTES: int = 60
    MIN_BALANCE_FOR_DRIVER: int = 1000
    PASSENGER_FEE: int = 1000
    DRIVER_BONUS: int = 10000
    
    # Spam prevention
    SPAM_TIME_WINDOW_MINUTES: int = 2
    SPAM_MAX_ATTEMPTS: int = 3
    
    # Message settings
    CONFIDENCE_THRESHOLD: float = 0.60
    CLEANUP_INTERVAL_SECONDS: int = 600
    
    # Location pagination
    LOCATIONS_PER_PAGE: int = 20
