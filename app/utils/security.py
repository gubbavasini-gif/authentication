from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Union
from jose import JWTError, jwt, ExpiredSignatureError
from passlib.context import CryptContext
import hashlib
import secrets
import string
import re
import uuid
from app.core.config import settings
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.users import User
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.core.database import get_db
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os
import base64

_key = settings.SECRET_KEY.encode()[:32].ljust(32, b'0')
_aesgcm = AESGCM(_key)

def encrypt_data(data: str) -> str:
    if not data:
        return ""

    nonce = os.urandom(12)
    ciphertext = _aesgcm.encrypt(nonce, data.encode(), None)

    return base64.b64encode(nonce + ciphertext).decode("utf-8")


def decrypt_data(encrypted_data: str) -> str:
    if not encrypted_data:
        return ""

    try:
        decoded = base64.b64decode(encrypted_data)
        nonce = decoded[:12]
        ciphertext = decoded[12:]

        return _aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")
    except Exception:
        return "Decryption Error"


security = HTTPBearer(auto_error=False)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
class PasswordHasher:
    """Handle password hashing and validation"""
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify plain password against hash"""
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception:
            return False
    
    @staticmethod
    def get_password_hash(password: str) -> str:
        """Generate password hash"""
        return pwd_context.hash(password)
    
    @staticmethod
    def generate_random_password(length: int = 12) -> str:
        """Generate a cryptographically secure random password"""
        if length < 8:
            raise ValueError("Password length must be at least 8 characters")
        while True:
            alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
            password = ''.join(secrets.choice(alphabet) for _ in range(length))
            if (
                len(password) >= 8 and
                any(c.islower() for c in password) and
                any(c.isupper() for c in password) and
                any(c.isdigit() for c in password) and
                any(c in "!@#$%^&*" for c in password)
            ):
                return password
    
    @staticmethod
    def validate_password_strength(password: str) -> tuple[bool, str]:
        """Validate password strength with detailed feedback"""
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        
        errors = []
        if not any(c.islower() for c in password):
            errors.append("at least one lowercase letter")
        if not any(c.isupper() for c in password):
            errors.append("at least one uppercase letter")
        if not any(c.isdigit() for c in password):
            errors.append("at least one digit")
        if not any(c in "!@#$%^&*" for c in password):
            errors.append("at least one special character (!@#$%^&*)")
        
        if errors:
            return False, f"Password must contain {', '.join(errors)}"
        
        return True, "Password is strong"
verify_password = PasswordHasher.verify_password
hash_password = PasswordHasher.get_password_hash
class JWTToken:
    """Handle JWT token creation and verification"""
    
    @staticmethod
    def create_token(
        data: Dict[str, Any],
        expires_delta: timedelta,
        token_type: str = "access"
    ) -> str:
        """Create a JWT token"""
        if not settings.SECRET_KEY:
            raise ValueError("SECRET_KEY not configured")
        
        to_encode = data.copy()
        expire = datetime.utcnow() + expires_delta
        to_encode.update({
            "exp": expire,
            "type": token_type,
            "iat": datetime.utcnow(),
            "jti": str(uuid.uuid4())  
        })
        
        encoded_jwt = jwt.encode(
            to_encode,
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )
        return encoded_jwt
    
    @staticmethod
    def create_access_token(data: Dict[str, Any]) -> str:
        """Create access token"""
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        return JWTToken.create_token(data, expires_delta, "access")
    
    @staticmethod
    def create_refresh_token(data: Dict[str, Any]) -> str:
        """Create refresh token"""
        expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        return JWTToken.create_token(data, expires_delta, "refresh")
    
    @staticmethod
    def verify_token(token: str, token_type: str = "access") -> Dict[str, Any]:
        """Verify JWT token and return payload"""
        if not settings.SECRET_KEY:
            raise ValueError("SECRET_KEY not configured")
        
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM]
            )
            
            if payload.get("type") != token_type:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=f"Invalid token type. Expected {token_type}"
                )
            
            return payload
            
        except ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired"
            )
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
    
    @staticmethod
    def hash_token(token: str) -> str:
        """Hash token for storage in database"""
        return hashlib.sha256(token.encode()).hexdigest()
    
    @staticmethod
    def extract_token_id(token: str) -> Optional[str]:
        """Extract token ID (jti) without full verification"""
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM],
                options={"verify_signature": False}
            )
            return payload.get("jti")
        except JWTError:
            return None
create_access_token = JWTToken.create_access_token
create_refresh_token = JWTToken.create_refresh_token
hash_token = JWTToken.hash_token

# ========== AUTHENTICATION ==========



async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current authenticated user"""

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    try:

        payload = JWTToken.verify_token(token, "access")

        user_id = payload.get("sub")

        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing user ID"
            )

        result = await db.execute(
            select(User).where(User.id == uuid.UUID(user_id))
        )

        user = result.scalars().first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )

        return user

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication failed: {str(e)}"
        )


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """Get current user if authenticated, otherwise return None"""

    if not credentials:
        return None

    try:
        return await get_current_user(credentials, db)

    except HTTPException:
        return None


# ========== DEVICE FINGERPRINT ==========
class DeviceFingerprint:
    """Generate and manage device fingerprints"""
    
    @staticmethod
    def generate_device_fingerprint(
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
        device_info: Optional[Dict] = None
    ) -> str:
        """Generate a unique device fingerprint"""
        components = []
        
        if user_agent:
            components.append(user_agent)
        if ip_address:
            components.append(ip_address)
        if device_info:
            components.append(str(device_info))
        
        if not components:
            return "unknown_device"
        
        fingerprint_string = "|".join(components)
        return hashlib.sha256(fingerprint_string.encode()).hexdigest()[:32]  
    
    @staticmethod
    def is_suspicious_login(
        stored_fingerprint: str,
        current_fingerprint: str,
        threshold: float = 0.7
    ) -> bool:
        """Check if login appears suspicious based on fingerprint similarity"""
        return stored_fingerprint != current_fingerprint
    
    @staticmethod
    def extract_device_info(user_agent: str) -> Dict[str, str]:
        """Extract device info from user agent"""
        info = {
            "browser": "unknown",
            "os": "unknown",
            "device": "unknown"
        }
        
        if "Mobile" in user_agent:
            info["device"] = "mobile"
        elif "Tablet" in user_agent:
            info["device"] = "tablet"
        else:
            info["device"] = "desktop"
        
        return info

# ========== OTP GENERATION AND VALIDATION ==========
class OTPService:
    """Handle OTP generation, validation, and tracking"""
    
    @staticmethod
    def generate_otp(length: int = 6, alphanumeric: bool = False) -> str:
        """Generate OTP"""
        if alphanumeric:
            characters = string.ascii_letters + string.digits
            characters = characters.replace('O', '').replace('0', '')
            characters = characters.replace('I', '').replace('1', '')
            characters = characters.replace('l', '').replace('|', '')
        else:
            characters = string.digits
        
        return ''.join(secrets.choice(characters) for _ in range(length))
    
    @staticmethod
    def hash_otp(otp: str) -> str:
        """Hash OTP for secure storage"""
        pepper = getattr(settings, "OTP_PEPPER", "")
        return hashlib.sha256(f"{otp}{pepper}".encode()).hexdigest()
    
    @staticmethod
    def verify_otp(otp: str, otp_hash: str) -> bool:
        """Verify OTP against hash"""
        return OTPService.hash_otp(otp) == otp_hash
    
    @staticmethod
    def get_expiry_time(minutes: int = 10) -> datetime:
        """Get OTP expiry time"""
        return datetime.utcnow() + timedelta(minutes=minutes)
    
    @staticmethod
    def is_expired(expiry_time: datetime) -> bool:
        """Check if OTP is expired"""
        return datetime.utcnow() > expiry_time
    
    @staticmethod
    def format_otp_display(otp: str) -> str:
        """Format OTP for display (e.g., 123-456)"""
        if len(otp) == 6:
            return f"{otp[:3]}-{otp[3:]}"
        return otp

# ========== UTILITY FUNCTIONS ==========
class ValidationUtils:
    """Collection of validation utilities"""
    
    EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    PHONE_REGEX = r'^\+?[1-9]\d{1,14}$' 
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        return re.match(ValidationUtils.EMAIL_REGEX, email) is not None
    
    @staticmethod
    def validate_phone(phone: str) -> bool:
        """Validate phone number format"""
        clean_phone = re.sub(r'[^\d+]', '', phone)
        return re.match(ValidationUtils.PHONE_REGEX, clean_phone) is not None
    
    @staticmethod
    def sanitize_phone_number(phone: str) -> str:
        """Sanitize phone number to E.164 format"""
        clean_phone = re.sub(r'[^\d+]', '', phone)
        if clean_phone.startswith('0'):
            clean_phone = clean_phone[1:]
        if len(clean_phone) == 10:
            return f"+91{clean_phone}"
        if len(clean_phone) == 12 and clean_phone.startswith('91'):
            return f"+{clean_phone}"
        if not clean_phone.startswith('+'):
            clean_phone = f"+{clean_phone}"
        
        return clean_phone
    
    @staticmethod
    def mask_email(email: str) -> str:
        """Mask email for display"""
        if "@" not in email:
            return email
        
        local_part, domain = email.split("@")
        if len(local_part) <= 2:
            return f"{local_part[0]}***@{domain}"
        
        masked_local = f"{local_part[0]}***{local_part[-1]}" if len(local_part) > 2 else local_part
        return f"{masked_local}@{domain}"
    
    @staticmethod
    def mask_phone(phone: str) -> str:
        """Mask phone number for display"""
        if len(phone) <= 4:
            return "****"
        if phone.startswith('+'):
            country_code = phone[:4] 
            last_four = phone[-4:]
            return f"{country_code}******{last_four}"
        
        return f"******{phone[-4:]}"

# ========== PERMISSION CHECKING ==========
class PermissionChecker:
    """Check user permissions for various actions"""
    
    @staticmethod
    def can_list_property(user: User, kyc_data: Optional[Dict] = None) -> bool:
        """Check if user can list properties"""
        if not user.is_active:
            return False
        if not (user.is_email_verified and user.is_phone_verified):
            return False
        if kyc_data:
            return (
                kyc_data.get("aadhaar_verified", False) and
                kyc_data.get("pan_verified", False) and
                kyc_data.get("liveness_check_passed", False)
            )
        
        return True
    
    @staticmethod
    def can_act_as_agent(user: User, kyc_data: Optional[Dict] = None) -> bool:
        """Check if user can act as agent"""
        if user.user_type not in ["agent", "builder"]:
            return False
        
        if not PermissionChecker.can_list_property(user, kyc_data):
            return False
        if kyc_data:
            return (
                kyc_data.get("rera_verified", False) and
                kyc_data.get("gst_verified", False) and
                kyc_data.get("bank_verified", False)
            )
        
        return False
def generate_uuid() -> str:
    """Generate a UUID string"""
    return str(uuid.uuid4())

def generate_secure_token(length: int = 32) -> str:
    """Generate a secure random token"""
    return secrets.token_urlsafe(length)
__all__ = [
    "PasswordHasher",
    "verify_password",
    "hash_password",
    "JWTToken",
    "create_access_token",
    "create_refresh_token",
    "hash_token",
    "get_current_user",
    "get_current_user_optional",
    "DeviceFingerprint",
    "OTPService",
    "ValidationUtils",
    "PermissionChecker",
    "generate_uuid",
    "generate_secure_token",
    "encrypt_data",
    "decrypt_data",
]
