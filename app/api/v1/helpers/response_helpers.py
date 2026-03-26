from typing import Any, Dict, Optional, List
from app.models.users import User
# from app.models.kyc import KYCVerification
import re

class ResponseHelpers:
    """Helper functions for creating standardized responses"""
    
    @staticmethod
    def create_user_response(user: User) -> Dict[str, Any]:
        """Create standardized user response"""
        return {
            "id": str(user.id),
            "phone": user.phone,
            "email": user.email,
            "user_type": user.user_type,
            "full_name": user.full_name,
            "is_email_verified": user.is_email_verified,
            "is_phone_verified": user.is_phone_verified,
            "account_status": user.account_status,
            "has_password": bool(user.password_hash),
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "updated_at": user.updated_at.isoformat() if user.updated_at else None,
            "profile_photo_url": user.profile_photo_url,
            "date_of_birth": user.date_of_birth.isoformat() if user.date_of_birth else None,
            "gender": user.gender
        }
    
    # @staticmethod
    # def create_kyc_status_response(kyc: KYCVerification, user: User) -> Dict[str, Any]:
    #     """Create standardized KYC status response"""
    #     can_list_property = (
    #         kyc.aadhaar_verified and 
    #         kyc.pan_verified and 
    #         kyc.liveness_check_passed
    #     )
        
    #     can_act_as_agent = (
    #         can_list_property and 
    #         kyc.rera_verified and 
    #         kyc.gst_verified and 
    #         kyc.bank_verified
    #     )
        
    #     return {
    #         "kyc_level": kyc.kyc_level,
    #         "verification_status": kyc.verification_status,
    #         "documents": {
    #             "aadhaar": {
    #                 "verified": kyc.aadhaar_verified,
    #                 "verified_at": kyc.aadhaar_verified_at.isoformat() if kyc.aadhaar_verified_at else None,
    #                 "name": kyc.aadhaar_name,
    #                 "masked_number": kyc.aadhaar_number_masked
    #             },
    #             "pan": {
    #                 "verified": kyc.pan_verified,
    #                 "verified_at": kyc.pan_verified_at.isoformat() if kyc.pan_verified_at else None,
    #                 "name": kyc.pan_name,
    #                 "masked_number": kyc.pan_number_masked
    #             },
    #             "selfie": {
    #                 "verified": kyc.liveness_check_passed,
    #                 "verified_at": kyc.liveness_check_at.isoformat() if kyc.liveness_check_at else None,
    #                 "selfie_url": kyc.selfie_url
    #             },
    #             "rera": {
    #                 "verified": kyc.rera_verified,
    #                 "verified_at": kyc.rera_verified_at.isoformat() if kyc.rera_verified_at else None,
    #                 "license_number": kyc.rera_license_number,
    #                 "state": kyc.rera_state,
    #                 "expiry_date": kyc.rera_expiry_date.isoformat() if kyc.rera_expiry_date else None
    #             },
    #             "gst": {
    #                 "verified": kyc.gst_verified,
    #                 "verified_at": kyc.gst_verified_at.isoformat() if kyc.gst_verified_at else None,
    #                 "gst_number": kyc.gst_number
    #             },
    #             "bank": {
    #                 "verified": kyc.bank_verified,
    #                 "verified_at": kyc.bank_verified_at.isoformat() if kyc.bank_verified_at else None,
    #                 "account_holder": kyc.bank_account_holder_name,
    #                 "masked_account": kyc.bank_account_number[-4:] if kyc.bank_account_number else None
    #             }
    #         },
    #         "permissions": {
    #             "can_list_property": can_list_property,
    #             "can_act_as_agent": can_act_as_agent and user.user_type in ["agent", "builder"],
    #             "can_contact_sellers": can_list_property or (user.is_email_verified and user.is_phone_verified)
    #         },
    #         "timestamps": {
    #             "submitted_at": kyc.submitted_at.isoformat() if kyc.submitted_at else None,
    #             "verified_at": kyc.verified_at.isoformat() if kyc.verified_at else None,
    #             "created_at": kyc.created_at.isoformat() if kyc.created_at else None
    #         }
    #     }
    
    @staticmethod
    def sanitize_identifier(identifier: str) -> tuple[bool, str, str]:
        """Sanitize and validate email/phone identifier"""
        if "@" in identifier:
            # Email validation
            email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if re.match(email_regex, identifier):
                return True, "email", identifier.lower()
            return False, "email", "Invalid email format"
        else:
            # Phone validation
            digits = re.sub(r'\D', '', identifier)
            if len(digits) == 10:
                return True, "phone", f"+91{digits}"
            elif len(digits) == 12 and digits.startswith('91'):
                return True, "phone", f"+{digits}"
            elif identifier.startswith('+') and len(digits) >= 10:
                return True, "phone", identifier
            return False, "phone", "Invalid phone number"
    
    # ========== NEW MASKING METHODS ==========
    
    @staticmethod
    def mask_email(email: str) -> str:
        """Mask email address for privacy (e.g., j***@gmail.com)"""
        if not email or '@' not in email:
            return email
        
        local_part, domain = email.split('@')
        
        if len(local_part) <= 1:
            masked_local = local_part[0] + '***'
        elif len(local_part) == 2:
            masked_local = local_part[0] + '***'
        else:
            masked_local = local_part[0] + '***' + local_part[-1]
        
        return f"{masked_local}@{domain}"
    
    @staticmethod
    def mask_phone(phone: str) -> str:
        """Mask phone number for privacy (e.g., +91******1234)"""
        if not phone:
            return phone
        
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)
        
        if len(digits) >= 10:
            # Keep country code if present
            if phone.startswith('+'):
                # Extract country code (usually +91 or similar)
                country_code_match = re.match(r'^(\+\d{1,3})', phone)
                if country_code_match:
                    country_code = country_code_match.group(1)
                    last_4 = digits[-4:]
                    return f"{country_code}******{last_4}"
                else:
                    last_4 = digits[-4:]
                    return f"+**{'*' * (len(digits)-6)}{last_4}"
            else:
                last_4 = digits[-4:]
                return f"{'*' * (len(digits)-4)}{last_4}"
        
        return phone
    
    @staticmethod
    def mask_pan(pan: str) -> str:
        """Mask PAN number (e.g., ABCDE****F)"""
        if not pan or len(pan) != 10:
            return pan
        return pan[:5] + '****' + pan[-1]
    
    @staticmethod
    def mask_aadhaar(aadhaar: str) -> str:
        """Mask Aadhaar number (e.g., XXXX-XXXX-1234)"""
        if not aadhaar or len(aadhaar) != 12:
            return aadhaar
        return f"XXXX-XXXX-{aadhaar[-4:]}"
    
    @staticmethod
    def format_datetime(dt) -> Optional[str]:
        """Format datetime to ISO string"""
        if dt:
            return dt.isoformat()
        return None
    
    @staticmethod
    def success_response(message: str, data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Standard success response"""
        response = {"success": True, "message": message}
        if data:
            response.update(data)
        return response
    
    @staticmethod
    def error_response(message: str, code: str = None) -> Dict[str, Any]:
        """Standard error response"""
        response = {"success": False, "message": message}
        if code:
            response["code"] = code
        return response