import random
import string
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class OTPService:
    """OTP Generation and Verification Service"""
    
    @staticmethod
    def generate_otp(length: int = None) -> str:
        """Generate numeric OTP"""
        if length is None:
            length = settings.OTP_LENGTH or 6
        
        return ''.join(random.choices(string.digits, k=length))
    
    @staticmethod
    def hash_otp(otp_code: str) -> str:
        """Simple hash without salt"""
        return hashlib.sha256(otp_code.encode()).hexdigest()
    
    @staticmethod
    def verify_otp(user_otp: str, stored_hash: str, original_otp: str) -> bool:
        """Verify OTP - simplified version"""
        # Direct comparison (for debugging)
        if user_otp == original_otp:
            return True
        
        # Hash comparison
        user_hash = hashlib.sha256(user_otp.encode()).hexdigest()
        return user_hash == stored_hash
    
    @staticmethod
    def get_expiry_time() -> datetime:
        """Get OTP expiry datetime"""
        # Return timezone-naive datetime (PostgreSQL stores as UTC)
        return datetime.utcnow() + timedelta(minutes=settings.OTP_EXPIRE_MINUTES or 10)
    
    @staticmethod
    def is_expired(expires_at: datetime) -> bool:
        """Check if OTP is expired - SIMPLIFIED"""
        # Convert both to naive UTC for comparison
        now = datetime.utcnow()
        
        # Log for debugging
        print(f"=== DEBUG is_expired ===")
        print(f"Now (UTC): {now}")
        print(f"Expires at: {expires_at}")
        print(f"Expires at type: {type(expires_at)}")
        print(f"Expires at tzinfo: {expires_at.tzinfo}")
        
        # If expires_at is timezone-aware, convert to naive UTC
        if expires_at.tzinfo is not None:
            # Convert to UTC
            expires_at_utc = expires_at.astimezone(tz=None).replace(tzinfo=None)
            print(f"Converted to naive UTC: {expires_at_utc}")
            print(f"Is expired? {now > expires_at_utc}")
            return now > expires_at_utc
        else:
            # Already naive, assume UTC
            print(f"Is expired? {now > expires_at}")
            return now > expires_at