from fastapi import APIRouter, Depends, HTTPException, status, Request, Form, Body
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials  
from datetime import datetime, timedelta
import logging
import re
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_,update


from app.core.database import get_db
from app.models.users import User, AccountStatus, UserType as UserTypeEnum
from app.models.otp import OTPVerification, IdentifierType
from app.models.session import UserSession, DeviceType, Platform
from app.schemas.auth import (
    UserRegisterRequest, UserLoginRequest, ChangePasswordRequest, 
    ForgotPasswordRequest, ResetPasswordRequest, TokenResponse, 
    UserResponse, LoginResponse, VerifyEmailOTPRequest, 
    VerifyPhoneOTPRequest, SimpleOTPVerifyRequest
)
from app.services.email_service import EmailService
from app.services.otp_service import OTPService
from app.utils.security import (
    PasswordHasher, DeviceFingerprint, 
    verify_password,create_access_token,create_refresh_token, hash_token,
    get_current_user
)
from app.core.config import settings
from app.api.v1.helpers.response_helpers import ResponseHelpers

logger = logging.getLogger(__name__)
router = APIRouter()
security = HTTPBearer()
email_service = EmailService()

# ========== HELPER FUNCTIONS ==========
def is_valid_email(email: str) -> bool:
    """Check if string is a valid email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def is_valid_phone(phone: str) -> bool:
    """Check if string is a valid phone number"""
    digits = re.sub(r'\D', '', phone)
    if len(digits) == 10: 
        return digits[0] in '6789'
    elif len(digits) == 12 and digits.startswith('91'): 
        return digits[2] in '6789'
    elif phone.startswith('+91') and len(digits) == 12: 
        return digits[2] in '6789'
    return False

def sanitize_phone(phone: str) -> str:
    """Sanitize phone number to standard format"""
    if not phone:
        return phone
    digits = re.sub(r'\D', '', phone)
    if len(digits) >= 10:
        last_10_digits = digits[-10:]
        if last_10_digits[0] not in '6789':
            return phone
        if len(digits) == 10:
            return f"+91{last_10_digits}"
        elif len(digits) == 12 and digits.startswith('91'):
            return f"+91{last_10_digits}"
        elif phone.startswith('+91'):
            return phone
        return f"+91{last_10_digits}"
    return phone

# ========== MOCK SMS SERVICE ==========
async def send_mock_sms(phone: str, otp: str):
    """
    Mock SMS service that logs the ACTUAL generated OTP to terminal
    This is for development only - in production, replace with actual SMS gateway
    """
    logger.info("=" * 50)
    logger.info("MOCK SMS SERVICE - DEVELOPMENT MODE")
    logger.info(f"To: {phone}")
    logger.info(f"OTP: {otp}")
    logger.info(f"Message: Your verification OTP is {otp}. Valid for {settings.OTP_EXPIRE_MINUTES} minutes.")
    logger.info("=" * 50)
    
    # Also print to console with clear formatting for development
    print("\n" + "=" * 60)
    print("📱 MOCK SMS SERVICE - DEVELOPMENT MODE")
    print("=" * 60)
    print(f"📞 To: {phone}")
    print(f"🔑 OTP: {otp}")
    print(f"⏱️  Valid for: {settings.OTP_EXPIRE_MINUTES} minutes")
    print(f"📝 Message: Your verification OTP is {otp}")
    print("=" * 60 + "\n")
    
    return True

# ========== REGISTRATION ==========
@router.post(
    "/register", 
    status_code=status.HTTP_201_CREATED,
    summary="Register new user",
    description="""
    **Registration Flow:**
    1. Create account using this endpoint
    2. OTPs will be sent to your email and phone
    3. Verify email using `/verify-email-otp`
    4. Verify phone using `/verify-phone-otp`
    5. Login using `/login` after verification
    
    **Note:** Login will fail until both email and phone are verified.
    """
)

async def register_user(
    request: UserRegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Register new user
    """
    logger.info(f"Registration attempt - Phone: {request.phone}, Email: {request.email}, User Type: {request.user_type}")
    
    # Validate passwords match if password is provided
    if request.password and request.confirm_password:
        if request.password != request.confirm_password:
            raise HTTPException(
                status_code=400, 
                detail="Password and confirm password do not match"
            )
    
    # Sanitize phone (request.phone already has +91 from validator)
    sanitized_phone = request.phone
    
    # Check for existing user
    result = await db.execute(
        select(User).where(
            or_(User.email == request.email, User.phone == sanitized_phone)
        )
    )
    existing_user = result.scalars().first()
    
    if existing_user:
        if existing_user.email == request.email:
            raise HTTPException(
                status_code=400, 
                detail="Email already registered. Please use a different email or try logging in."
            )
        else:
            raise HTTPException(
                status_code=400, 
                detail="Phone number already registered. Please use a different number or try logging in."
            )
    
    # Prevent admin registration
    if request.user_type == UserTypeEnum.ADMIN:
        raise HTTPException(
            status_code=403, 
            detail="Admin registration is not allowed. Please select a different user type."
        )
    
    try:
        # Create user
        password_hash = PasswordHasher.get_password_hash(request.password) if request.password else None
        user = User(
            phone=sanitized_phone,
            email=request.email,
            password_hash=password_hash,
            user_type=request.user_type.value,
            full_name=request.full_name,
            account_status=AccountStatus.PARTIALLY_VERIFIED.value,
            is_active=True,
            is_email_verified=False,
            is_phone_verified=False
        )
        
        db.add(user)
        await db.flush()
        
        # Generate OTPs
        expires_at = OTPService.get_expiry_time()
        
        # Generate email OTP
        email_otp = OTPService.generate_otp()
        db.add(OTPVerification(
            identifier=request.email,
            identifier_type=IdentifierType.EMAIL.value,
            otp_code=email_otp,
            otp_hash=OTPService.hash_otp(email_otp),
            user_id=user.id,
            expires_at=expires_at,
        ))
        
        # Generate phone OTP
        phone_otp = OTPService.generate_otp()
        db.add(OTPVerification(
            identifier=sanitized_phone,
            identifier_type=IdentifierType.PHONE.value,
            otp_code=phone_otp,
            otp_hash=OTPService.hash_otp(phone_otp),
            user_id=user.id,
            expires_at=expires_at,
        ))
        
        await db.commit()
        
    except Exception as e:
        await db.rollback()
        logger.error(f"Registration failed: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail="Registration failed. Please try again later."
        )
    
    # Send email OTP
    email_sent = False
    try:
        await email_service.send_otp_email(
            to_email=request.email,
            otp_code=email_otp,
            user_name=request.full_name or request.email.split('@')[0]
        )
        email_sent = True
        logger.info(f"Email OTP sent to: {request.email}")
    except Exception as e:
        logger.error(f"Failed to send email OTP: {e}")
    
    # Send mock SMS OTP (logs to terminal with actual OTP)
    await send_mock_sms(sanitized_phone, phone_otp)
    
    # Create user response
    user_response = {
        "id": user.id,
        "phone": user.phone,
        "email": user.email,
        "user_type": user.user_type,
        "full_name": user.full_name,
        "is_email_verified": user.is_email_verified,
        "is_phone_verified": user.is_phone_verified,
        "account_status": user.account_status,
        "has_password": bool(user.password_hash),
        "created_at": user.created_at,
        "updated_at": user.updated_at
    }
    
    return {
        "success": True,
        "message": "Registration successful! Please verify your email and phone.",
        "user": user_response,
        "requires_verification": True,
        "verification": {
            "email": {
                "sent": email_sent,
                "verified": False,
                "expires_in": f"{settings.OTP_EXPIRE_MINUTES} minutes"
            },
            "phone": {
                "sent": True,
                "verified": False,
                "expires_in": f"{settings.OTP_EXPIRE_MINUTES} minutes"
            }
        },
        "next_step": "verify_otp"
    }

# ========== LOGIN ==========

@router.post(
    "/login",
    response_model=LoginResponse,
    summary="User login",
    description="""
    Login with email or phone and password.
    
    **Important:** 
    - Both email and phone must be verified before first login
    - If verification is pending, you'll receive a helpful error message
    - Use `/verify-email-otp` and `/verify-phone-otp` to complete verification
    """
)
async def login(
    request: UserLoginRequest,
    db: AsyncSession = Depends(get_db),
    req: Request = None
):

    identifier = request.identifier.strip()

    try:

        # =========================
        # IDENTIFIER CHECK
        # =========================
        if "@" in identifier:

            if not is_valid_email(identifier):
                raise HTTPException(status_code=400, detail="Invalid email format")

            result = await db.execute(
                select(User).where(User.email == identifier.lower())
            )
            user = result.scalars().first()

            identifier_type = "email"

        else:

            if not is_valid_phone(identifier):
                raise HTTPException(status_code=400, detail="Invalid phone number")

            sanitized_phone = sanitize_phone(identifier)

            result = await db.execute(
                select(User).where(User.phone == sanitized_phone)
            )
            user = result.scalars().first()

            identifier_type = "phone"


        if not user:
            raise HTTPException(
                status_code=401,
                detail=f"No account found with this {identifier_type}"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=403,
                detail="Account is deactivated. Please contact support."
            )


        # =========================
        # VERIFICATION CHECKS
        # =========================

        if not user.is_email_verified and user.user_type != UserTypeEnum.ADMIN.value:
            raise HTTPException(
                status_code=403,
                detail={
                    "message": "Email not verified",
                    "code": "EMAIL_NOT_VERIFIED",
                    "action": "Please verify your email using /verify-email-otp",
                    "resend_endpoint": "/api/v1/resend-email-otp"
                }
            )

        if not user.is_phone_verified and user.user_type != UserTypeEnum.ADMIN.value:
            raise HTTPException(
                status_code=403,
                detail={
                    "message": "Phone not verified",
                    "code": "PHONE_NOT_VERIFIED",
                    "action": "Please verify your phone using /verify-phone-otp",
                    "resend_endpoint": "/api/v1/resend-phone-otp"
                }
            )

        if user.account_status in [
            AccountStatus.PENDING_VERIFICATION.value,
            AccountStatus.PARTIALLY_VERIFIED.value
        ] and user.user_type != UserTypeEnum.ADMIN.value:

            missing = []

            if not user.is_email_verified:
                missing.append("email")

            if not user.is_phone_verified:
                missing.append("phone")

            raise HTTPException(
                status_code=403,
                detail={
                    "message": f"Account not fully verified. Missing: {', '.join(missing)} verification",
                    "code": "VERIFICATION_PENDING",
                    "missing_verification": missing,
                    "action": f"Please verify your {', '.join(missing)}"
                }
            )


        # =========================
        # PASSWORD CHECK
        # =========================

        if not user.password_hash:
            raise HTTPException(
                status_code=400,
                detail="Please set a password first using 'forgot password'"
            )

        if not verify_password(request.password, user.password_hash):
            raise HTTPException(
                status_code=401,
                detail="Invalid password"
            )


        # =========================
        # UPDATE LAST LOGIN
        # =========================

        await db.execute(
            update(User)
            .where(User.id == user.id)
            .values(last_login_at=datetime.utcnow())
        )


        # =========================
        # TOKEN GENERATION
        # =========================

        access_token = create_access_token(
            data={
                "sub": str(user.id),
                 "user_type": user.user_type
          }
        )

        refresh_token = create_refresh_token(
            data={
                "sub": str(user.id),
                "user_type": user.user_type
            } 
      )
       


        # =========================
        # SESSION CREATION
        # =========================

        ip_address = req.client.host if req else "127.0.0.1"
        user_agent = req.headers.get("user-agent") if req else "Unknown"

        session = UserSession(
            user_id=user.id,
            access_token_hash=hash_token(access_token),
            refresh_token_hash=hash_token(refresh_token),
            device_type=DeviceType.WEB.value,
            device_id=DeviceFingerprint.generate_device_fingerprint(user_agent, ip_address),
            device_name="Web Browser",
            platform=Platform.WEB.value,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
            refresh_expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        )

        db.add(session)

        await db.commit()


    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        logger.error(f"Login failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Login failed. Please try again."
        )


    # =========================
    # PROFILE COMPLETION CHECK
    # =========================

    requires_profile_completion = not (
        user.full_name
        and hasattr(user, 'date_of_birth')
        and user.date_of_birth
        and hasattr(user, 'gender')
        and user.gender
    )


    # =========================
    # USER RESPONSE
    # =========================

    user_response = UserResponse(
        id=user.id,
        phone=user.phone,
        email=user.email,
        user_type=user.user_type,
        full_name=user.full_name,
        is_email_verified=user.is_email_verified,
        is_phone_verified=user.is_phone_verified,
        account_status=user.account_status,
        has_password=bool(user.password_hash),
        created_at=user.created_at,
        updated_at=user.updated_at
    )


    # =========================
    # ADMIN AUTO VERIFY
    # =========================

    if user.user_type == UserTypeEnum.ADMIN.value:

        await db.execute(
            update(User)
            .where(User.id == user.id)
            .values(
                is_email_verified=True,
                is_phone_verified=True,
                account_status=AccountStatus.ACTIVE.value
            )
        )

        await db.commit()

        requires_profile_completion = False


    return LoginResponse(
        user=user_response,
        tokens=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        ),
        biometric_enabled=False,
        requires_password_set=False,
        requires_profile_completion=requires_profile_completion
    )



# ========== OTP VERIFICATION ==========

@router.post(
    "/verify-email-otp",
    summary="Verify email OTP",
    description="Verify the OTP sent to your email during registration. Required before login."
)
async def verify_email_otp(
    request: VerifyEmailOTPRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Verify email OTP - No authentication required
    User verifies their email using OTP sent to their email
    """

    # Find user by email
    result = await db.execute(
        select(User).where(User.email == request.email.lower())
    )
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="No account found with this email"
        )

    if user.is_email_verified:
        raise HTTPException(
            status_code=400,
            detail="Email already verified"
        )

    # Find OTP record
    result = await db.execute(
        select(OTPVerification)
        .where(
            OTPVerification.identifier == user.email,
            OTPVerification.identifier_type == IdentifierType.EMAIL.value,
            OTPVerification.otp_code == request.otp,
            OTPVerification.is_verified == False,
            OTPVerification.user_id == user.id
        )
        .order_by(OTPVerification.created_at.desc())
    )

    otp_record = result.scalars().first()

    if not otp_record:

        # Check if OTP was already used
        result = await db.execute(
            select(OTPVerification).where(
                OTPVerification.identifier == user.email,
                OTPVerification.identifier_type == IdentifierType.EMAIL.value,
                OTPVerification.otp_code == request.otp,
                OTPVerification.is_verified == True,
                OTPVerification.user_id == user.id
            )
        )

        used_otp = result.scalars().first()

        if used_otp:
            raise HTTPException(
                status_code=400,
                detail="OTP has already been used"
            )

        raise HTTPException(
            status_code=400,
            detail="Invalid OTP"
        )

    # Check if OTP expired
    if OTPService.is_expired(otp_record.expires_at):
        raise HTTPException(
            status_code=400,
            detail="OTP has expired. Please request a new one."
        )

    # Mark OTP as verified
    otp_record.is_verified = True
    otp_record.verified_at = datetime.utcnow()

    # Update user verification status
    user.is_email_verified = True
    user.email_verified_at = datetime.utcnow()

    # Update account status
    if user.is_email_verified and user.is_phone_verified:
        user.account_status = AccountStatus.ACTIVE.value
    elif user.is_email_verified or user.is_phone_verified:
        user.account_status = AccountStatus.PARTIALLY_VERIFIED.value

    await db.commit()

    return {
        "success": True,
        "message": "Email verified successfully!",
        "verification_type": "email",
        "is_verified": True,
        "email_verified": user.is_email_verified,
        "phone_verified": user.is_phone_verified,
        "account_status": user.account_status,
        "all_verified": user.is_email_verified and user.is_phone_verified
    }



# ========== VERIFY PHONE OTP ==========

@router.post(
    "/verify-phone-otp",
    summary="Verify phone OTP",
    description="Verify the OTP sent to your phone during registration. Required before login."
)
async def verify_phone_otp(
    request: VerifyPhoneOTPRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Verify phone OTP - No authentication required
    User verifies their phone using OTP sent to their phone
    """

    sanitized_phone = sanitize_phone(request.phone)

    # Find user by phone
    result = await db.execute(
        select(User).where(User.phone == sanitized_phone)
    )
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="No account found with this phone number"
        )

    if user.is_phone_verified:
        raise HTTPException(
            status_code=400,
            detail="Phone already verified"
        )

    # Find OTP record
    result = await db.execute(
        select(OTPVerification)
        .where(
            OTPVerification.identifier == user.phone,
            OTPVerification.identifier_type == IdentifierType.PHONE.value,
            OTPVerification.otp_code == request.otp,
            OTPVerification.is_verified == False,
            OTPVerification.user_id == user.id
        )
        .order_by(OTPVerification.created_at.desc())
    )

    otp_record = result.scalars().first()

    if not otp_record:

        # Check if OTP was already used
        result = await db.execute(
            select(OTPVerification).where(
                OTPVerification.identifier == user.phone,
                OTPVerification.identifier_type == IdentifierType.PHONE.value,
                OTPVerification.otp_code == request.otp,
                OTPVerification.is_verified == True,
                OTPVerification.user_id == user.id
            )
        )

        used_otp = result.scalars().first()

        if used_otp:
            raise HTTPException(
                status_code=400,
                detail="OTP has already been used"
            )

        raise HTTPException(
            status_code=400,
            detail="Invalid OTP"
        )

    # Check if OTP expired
    if OTPService.is_expired(otp_record.expires_at):
        raise HTTPException(
            status_code=400,
            detail="OTP has expired. Please request a new one."
        )

    # Mark OTP as verified
    otp_record.is_verified = True
    otp_record.verified_at = datetime.utcnow()

    # Update user verification status
    user.is_phone_verified = True
    user.phone_verified_at = datetime.utcnow()

    # Update account status
    if user.is_email_verified and user.is_phone_verified:
        user.account_status = AccountStatus.ACTIVE.value
    elif user.is_email_verified or user.is_phone_verified:
        user.account_status = AccountStatus.PARTIALLY_VERIFIED.value

    await db.commit()

    return {
        "success": True,
        "message": "Phone verified successfully!",
        "verification_type": "phone",
        "is_verified": True,
        "email_verified": user.is_email_verified,
        "phone_verified": user.is_phone_verified,
        "account_status": user.account_status,
        "all_verified": user.is_email_verified and user.is_phone_verified
    }



# ========== RESEND OTP ==========
@router.post(
    "/resend-email-otp",
    summary="Resend email OTP",
    description="Resend verification OTP to email if expired or not received."
)


async def resend_email_otp(
    email: str = Form(..., description="Email address"),
    db: AsyncSession = Depends(get_db)
):
    """
    Resend email OTP
    """

    email = email.lower().strip()

    # Find user
    result = await db.execute(
        select(User).where(User.email == email)
    )
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.is_email_verified:
        raise HTTPException(status_code=400, detail="Email already verified")

    try:
        # Generate new OTP
        otp_code = OTPService.generate_otp()
        expires_at = OTPService.get_expiry_time()

        # Invalidate previous OTPs
        await db.execute(
            update(OTPVerification)
            .where(
                OTPVerification.identifier == user.email,
                OTPVerification.identifier_type == IdentifierType.EMAIL.value,
                OTPVerification.user_id == user.id,
                OTPVerification.is_verified == False
            )
            .values(
                is_verified=True,
                verified_at=datetime.utcnow()
            )
        )

        # Create new OTP
        otp_record = OTPVerification(
            identifier=user.email,
            identifier_type=IdentifierType.EMAIL.value,
            otp_code=otp_code,
            otp_hash=OTPService.hash_otp(otp_code),
            user_id=user.id,
            expires_at=expires_at,
        )

        db.add(otp_record)

        await db.commit()

    except Exception as e:

        await db.rollback()

        logger.error(f"Failed to resend email OTP: {str(e)}")

        raise HTTPException(
            status_code=500,
            detail=f"Failed to resend OTP: {str(e)}"
        )

    # Send OTP email
    try:
        await email_service.send_otp_email(
            to_email=user.email,
            otp_code=otp_code,
            user_name=user.full_name or user.email.split("@")[0]
        )
    except Exception as e:
        logger.error(f"Failed to send email OTP: {e}")
        raise HTTPException(status_code=500, detail="Failed to send OTP email")

    return {
        "success": True,
        "message": "OTP sent to your email",
        "email": user.email,
        "masked_email": ResponseHelpers.mask_email(user.email),
        "expires_in": f"{settings.OTP_EXPIRE_MINUTES} minutes"
    }


@router.post(
    "/resend-phone-otp",
    summary="Resend phone OTP",
    description="Resend verification OTP to phone if expired or not received."
)
async def resend_phone_otp(
    phone: str = Form(..., description="Phone number"),
    db: AsyncSession = Depends(get_db)
):
    """
    Resend phone OTP
    """

    sanitized_phone = sanitize_phone(phone)

    # Find user
    result = await db.execute(
        select(User).where(User.phone == sanitized_phone)
    )
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.is_phone_verified:
        raise HTTPException(status_code=400, detail="Phone already verified")

    try:
        # Generate new OTP
        otp_code = OTPService.generate_otp()
        expires_at = OTPService.get_expiry_time()

        # Invalidate old OTPs
        await db.execute(
            update(OTPVerification)
            .where(
                OTPVerification.identifier == user.phone,
                OTPVerification.identifier_type == IdentifierType.PHONE.value,
                OTPVerification.user_id == user.id,
                OTPVerification.is_verified == False
            )
            .values(
                is_verified=True,
                verified_at=datetime.utcnow()
            )
        )

        # Create new OTP record
        otp_record = OTPVerification(
            identifier=user.phone,
            identifier_type=IdentifierType.PHONE.value,
            otp_code=otp_code,
            otp_hash=OTPService.hash_otp(otp_code),
            user_id=user.id,
            expires_at=expires_at,
        )

        db.add(otp_record)

        await db.commit()

    except Exception as e:

        await db.rollback()

        logger.error(f"Failed to resend phone OTP: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to resend OTP"
        )

    # Send mock SMS OTP with actual OTP
    await send_mock_sms(user.phone, otp_code)

    return {
        "success": True,
        "message": "OTP sent to your phone",
        "phone": user.phone,
        "masked_phone": ResponseHelpers.mask_phone(user.phone),
        "expires_in": f"{settings.OTP_EXPIRE_MINUTES} minutes"
    }


# ========== FORGOT PASSWORD ==========
@router.post(
    "/forgot-password",
    summary="Forgot password",
    description="Request password reset OTP via email or phone."
)
async def forgot_password(
    request: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Request password reset OTP
    """

    identifier = request.identifier.strip()

    # Determine identifier type
    if "@" in identifier:

        if not is_valid_email(identifier):
            raise HTTPException(status_code=400, detail="Invalid email format")

        result = await db.execute(
            select(User).where(User.email == identifier.lower())
        )
        user = result.scalars().first()

        identifier_type = "email"

    else:

        if not is_valid_phone(identifier):
            raise HTTPException(status_code=400, detail="Invalid phone number")

        sanitized_phone = sanitize_phone(identifier)

        result = await db.execute(
            select(User).where(User.phone == sanitized_phone)
        )
        user = result.scalars().first()

        identifier_type = "phone"

    if not user:
        raise HTTPException(
            status_code=404,
            detail=f"No account found with this {identifier_type}"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Account is deactivated. Please contact support."
        )

    otp = OTPService.generate_otp()
    expires_at = OTPService.get_expiry_time()

    otp_record = OTPVerification(
        identifier=user.email if identifier_type == "email" else user.phone,
        identifier_type=IdentifierType.EMAIL.value if identifier_type == "email" else IdentifierType.PHONE.value,
        otp_code=otp,
        otp_hash=OTPService.hash_otp(otp),
        user_id=user.id,
        expires_at=expires_at,
    )

    db.add(otp_record)

    await db.commit()

    if identifier_type == "email":
        await email_service.send_password_reset_email(user.email, otp)
        masked = ResponseHelpers.mask_email(user.email)
    else:
        await send_mock_sms(user.phone, otp)
        masked = ResponseHelpers.mask_phone(user.phone)

    return {
        "success": True,
        "message": f"Password reset OTP sent to your {identifier_type}",
        "identifier_type": identifier_type,
        "masked_identifier": masked,
        "expires_in": f"{settings.OTP_EXPIRE_MINUTES} minutes"
    }



# ========== RESET PASSWORD ==========


@router.post(
    "/reset-password",
    summary="Reset password",
    description="Reset password using OTP received via forgot password."
)
async def reset_password(
    request: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Reset password using OTP
    """

    identifier = request.identifier.strip()

    if "@" in identifier:

        if not is_valid_email(identifier):
            raise HTTPException(status_code=400, detail="Invalid email format")

        result = await db.execute(
            select(User).where(User.email == identifier.lower())
        )
        user = result.scalars().first()

        identifier_type = "email"

    else:

        if not is_valid_phone(identifier):
            raise HTTPException(status_code=400, detail="Invalid phone number")

        sanitized_phone = sanitize_phone(identifier)

        result = await db.execute(
            select(User).where(User.phone == sanitized_phone)
        )
        user = result.scalars().first()

        identifier_type = "phone"

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Account is deactivated"
        )

    result = await db.execute(
        select(OTPVerification)
        .where(
            OTPVerification.identifier == (user.email if identifier_type == "email" else user.phone),
            OTPVerification.identifier_type == (IdentifierType.EMAIL.value if identifier_type == "email" else IdentifierType.PHONE.value),
            OTPVerification.otp_code == request.otp,
            OTPVerification.is_verified == False,
            OTPVerification.user_id == user.id
        )
        .order_by(OTPVerification.created_at.desc())
    )

    otp_record = result.scalars().first()

    if not otp_record:
        raise HTTPException(
            status_code=400,
            detail="Invalid OTP"
        )

    if OTPService.is_expired(otp_record.expires_at):
        raise HTTPException(
            status_code=400,
            detail="OTP has expired"
        )

    otp_record.is_verified = True
    otp_record.verified_at = datetime.utcnow()

    user.password_hash = PasswordHasher.get_password_hash(request.new_password)

    await db.execute(
        update(UserSession)
        .where(
            UserSession.user_id == user.id,
            UserSession.is_active == True
        )
        .values(
            is_active=False,
            revoked_at=datetime.utcnow(),
            revocation_reason="Password reset"
        )
    )

    await db.commit()

    return {
        "success": True,
        "message": "Password reset successfully",
        "user_id": str(user.id)
    }


# ========== CHANGE PASSWORD ==========

@router.post(
    "/change-password",
    summary="Change password",
    description="Change password (requires authentication)."
)
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Change password (requires authentication)
    """

    if not verify_password(request.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )

    if verify_password(request.new_password, current_user.password_hash):
        raise HTTPException(
            status_code=400,
            detail="New password cannot be same as current password"
        )

    current_user.password_hash = PasswordHasher.get_password_hash(request.new_password)

    await db.commit()

    return {
        "success": True,
        "message": "Password changed successfully"
    }


# ========== USER INFO ==========
@router.get(
    "/me", 
    response_model=UserResponse,
    summary="Get current user",
    description="Get information about the currently authenticated user."
)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user info
    """
    return UserResponse(
        id=current_user.id,
        phone=current_user.phone,
        email=current_user.email,
        user_type=current_user.user_type,
        full_name=current_user.full_name,
        is_email_verified=current_user.is_email_verified,
        is_phone_verified=current_user.is_phone_verified,
        account_status=current_user.account_status,
        has_password=bool(current_user.password_hash),
        created_at=current_user.created_at,
        updated_at=current_user.updated_at
    )

# ========== LOGOUT ==========

@router.post(
    "/logout",
    summary="Logout",
    description="Logout user and invalidate current session."
)
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Logout user and invalidate current session
    """

    token = credentials.credentials
    token_hash = hash_token(token)

    # Find active session
    result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == current_user.id,
            UserSession.access_token_hash == token_hash,
            UserSession.is_active == True
        )
    )

    session = result.scalars().first()

    if session:

        await db.execute(
            update(UserSession)
            .where(UserSession.id == session.id)
            .values(
                is_active=False,
                revoked_at=datetime.utcnow(),
                revocation_reason="User logged out"
            )
        )

        await db.commit()

    return {
        "success": True,
        "message": "Successfully logged out"
    }


@router.get(
    "/verification-status",
    summary="Verification status",
    description="Get email and phone verification status for current user."
)
async def get_verification_status(
    current_user: User = Depends(get_current_user)
):
    """
    Get user verification status
    """
    if current_user.user_type == UserTypeEnum.ADMIN.value:
        return {
            "is_admin": True,
            "requires_verification": False,
            "email_verified": True,
            "phone_verified": True,
            "account_status": current_user.account_status
        }
    
    return {
        "is_admin": False,
        "requires_verification": not (current_user.is_email_verified and current_user.is_phone_verified),
        "email_verified": current_user.is_email_verified,
        "phone_verified": current_user.is_phone_verified,
        "email_verified_at": current_user.email_verified_at,
        "phone_verified_at": current_user.phone_verified_at,
        "account_status": current_user.account_status
    }