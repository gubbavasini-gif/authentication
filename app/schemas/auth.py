from pydantic import BaseModel, EmailStr, Field, validator, model_validator
from typing import Optional, Literal
from enum import Enum
import re
from datetime import date, datetime
import uuid

class UserType(str, Enum):
    BUYER = "buyer"
    SELLER = "seller"
    AGENT = "agent"
    BUILDER = "builder"
    ADMIN = "admin"
class UserRegisterRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    email: EmailStr
    user_type: UserType = UserType.BUYER
    full_name: Optional[str] = None
    password: Optional[str] = None
    confirm_password: Optional[str] = None
    
    @validator('phone')
    def validate_phone(cls, v):
        digits = re.sub(r'\D', '', v)
        if len(digits) < 10:
            raise ValueError('Phone number must be at least 10 digits')
        if not re.match(r'^[6-9]\d{9}$', digits):
            raise ValueError('Phone number must be a valid Indian mobile number (starting with 6, 7, 8, or 9)')
        return f"+91{digits}"
    
    @validator('password')
    def validate_password(cls, v, values):
        if v is None:
            return v
        
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character')
        if re.search(r'\s', v):
            raise ValueError('Password cannot contain spaces')
        return v
# ========== LOGIN SCHEMAS ==========
class UserLoginRequest(BaseModel):
    identifier: str
    password: str

# ========== OTP VERIFICATION SCHEMAS ==========
class VerifyEmailOTPRequest(BaseModel):
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6)
    
    @validator('otp')
    def validate_otp_format(cls, v):
        if not v.isdigit():
            raise ValueError('OTP must contain only digits')
        return v

class VerifyPhoneOTPRequest(BaseModel):
    phone: str
    otp: str = Field(..., min_length=6, max_length=6)
    
    @validator('phone')
    def validate_phone(cls, v):
        digits = re.sub(r'\D', '', v)
        if len(digits) < 10:
            raise ValueError('Phone number must be at least 10 digits')
        return v
    
    @validator('otp')
    def validate_otp_format(cls, v):
        if not v.isdigit():
            raise ValueError('OTP must contain only digits')
        return v

class SimpleOTPVerifyRequest(BaseModel):
    otp_code: str = Field(..., min_length=6, max_length=6)
    
    @validator('otp_code')
    def validate_otp_format(cls, v):
        if not v.isdigit():
            raise ValueError('OTP must contain only digits')
        return v
class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
    confirm_password: str
    
    @validator('new_password')
    def validate_new_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character')
        return v
    
    @validator('confirm_password')
    def passwords_match(cls, v, values):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v

class ForgotPasswordRequest(BaseModel):
    identifier: str 

class ResetPasswordRequest(BaseModel):
    identifier: str
    otp: str
    new_password: str
    
    @validator('new_password')
    def validate_new_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character')
        return v

# ========== PROFILE SCHEMAS ==========
class CompleteProfileRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    
    @validator('gender')
    def validate_gender(cls, v):
        if v and v not in ['male', 'female', 'other']:
            raise ValueError('Gender must be male, female, or other')
        return v
    
    @validator('date_of_birth')
    def validate_date_of_birth(cls, v):
        if v:
            today = date.today()
            age = today.year - v.year - ((today.month, today.day) < (v.month, v.day))
            if age < 18:
                raise ValueError('Must be 18 years or older')
            if age > 120:
                raise ValueError('Invalid date of birth')
        return v

# ========== PROFESSIONAL REGISTRATION ==========
class ProfessionalRegistrationRequest(BaseModel):
    user_type: Literal[UserType.AGENT, UserType.BUILDER]

# ========== RESPONSE SCHEMAS ==========
class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int

class UserResponse(BaseModel):
    id: uuid.UUID
    phone: str
    email: str
    user_type: str
    full_name: Optional[str]
    is_email_verified: bool
    is_phone_verified: bool
    account_status: str
    has_password: bool = True
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class LoginResponse(BaseModel):
    user: UserResponse
    tokens: TokenResponse
    biometric_enabled: bool
    requires_password_set: bool = False
    requires_profile_completion: bool = False

class AdminCreateUserRequest(BaseModel):
    email: EmailStr
    phone: str
    password: str
    user_type: UserType
    full_name: str
    is_email_verified: bool = True
    is_phone_verified: bool = True
    is_active: bool = True
    
    @validator('phone')
    def validate_phone(cls, v):
        digits = re.sub(r'\D', '', v)
        if len(digits) < 10:
            raise ValueError('Phone number must be at least 10 digits')
        return f"+91{digits}"

class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    user_type: Optional[UserType] = None
    account_status: Optional[str] = None
    is_active: Optional[bool] = None
    is_email_verified: Optional[bool] = None
    is_phone_verified: Optional[bool] = None
    
    @validator('full_name')
    def validate_full_name(cls, v):
        if v and len(v) < 2:
            raise ValueError('Full name must be at least 2 characters')
        return v