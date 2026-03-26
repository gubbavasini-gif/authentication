from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime

from app.models.kyc import KYCVerification
from app.models.kyc import KYCDocument

from app.utils.verification_utils import save_file, extract_data_from_document


from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import re
import logging
from enum import Enum

from app.models.users import User, UserType
from app.models.kyc import KYCVerification, ProfessionalKYC, KYCLevel, VerificationStatus





async def create_or_get_kyc(db: AsyncSession, user_id):
    result = await db.execute(
        select(KYCVerification).where(KYCVerification.user_id == user_id)
    )

    kyc = result.scalars().first()

    if not kyc:
        kyc = KYCVerification(
            user_id=user_id,
            verification_status="PENDING",
            submitted_at=datetime.utcnow(),
            created_at=datetime.utcnow()
        )

        db.add(kyc)
        await db.commit()
        await db.refresh(kyc)

    return kyc


async def upload_and_process_document(
    db: AsyncSession,
    file,
    user_id,
    kyc_id,
    doc_type
):
    file_path = await save_file(file)

    # Skip OCR for PHOTO uploads
    if doc_type == "PHOTO":
        extracted_data = None
    else:
        extracted_data = await extract_data_from_document(file_path, doc_type)

    document = KYCDocument(
        user_id=user_id,
        kyc_verification_id=kyc_id,
        document_type=doc_type,
        document_url=file_path,
        file_name=file.filename,
        file_size_bytes=file.size,
        uploaded_at=datetime.utcnow(),
        ocr_extracted_data=extracted_data
    )

    db.add(document)
    await db.commit()
    await db.refresh(document)

    return document


logger = logging.getLogger(__name__)

class KYCService:
    """KYC service with separate professional documents for agents/builders"""
    
    NON_KYC_USER_TYPES = ["admin"]
    KYC_REQUIRED_USER_TYPES = ["buyer", "seller", "agent", "builder"]
    PROFESSIONAL_USER_TYPES = ["agent", "builder"]
    
    # ========== VALIDATION METHODS ==========
    
    @staticmethod
    def validate_aadhaar(aadhaar_number: str) -> Tuple[bool, str]:
        """Validate Aadhaar number format"""
        if not aadhaar_number or not isinstance(aadhaar_number, str):
            return False, "Aadhaar number is required"
        
        cleaned = re.sub(r'[\s-]', '', aadhaar_number)
        
        if not cleaned.isdigit() or len(cleaned) != 12:
            return False, "Aadhaar must be 12 digits"
        
        if cleaned == '123456789012' or cleaned.startswith('0000'):
            return False, "Invalid Aadhaar number"
        
        return True, "Valid Aadhaar format"
    
    @staticmethod
    def validate_pan(pan_number: str) -> Tuple[bool, str]:
        """Validate PAN number format"""
        if not pan_number or not isinstance(pan_number, str):
            return False, "PAN number is required"
        
        pan_number = pan_number.upper().strip()
        pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$'
        
        if not re.match(pattern, pan_number):
            return False, "Invalid PAN format. Should be ABCDE1234F"
        
        return True, "Valid PAN format"
    
    @staticmethod
    def validate_gst(gst_number: str) -> Tuple[bool, str]:
        """Validate GST number format"""
        if not gst_number:
            return False, "GST number is required"
        
        gst_number = gst_number.upper().strip()
        pattern = r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$'
        
        if not re.match(pattern, gst_number):
            return False, "Invalid GST format"
        
        return True, "Valid GST format"
    
    # ========== KYC REQUIREMENTS ==========
    
    @staticmethod
    def requires_professional_kyc(user_type: str) -> bool:
        """Check if user type requires professional KYC"""
        return user_type in KYCService.PROFESSIONAL_USER_TYPES
    
    @staticmethod
    def get_basic_document_requirements() -> List[Dict]:
        """Get basic document requirements (for all users)"""
        return [
            {
                "document_id": "aadhaar",
                "name": "Aadhaar Card",
                "description": "Government identity proof with 12-digit number",
                "instructions": "Upload a clear photo/scan of your Aadhaar card",
                "is_required": True,
                "verification_field": "aadhaar_verified"
            },
            {
                "document_id": "pan",
                "name": "PAN Card",
                "description": "Tax identification card with 10-digit PAN",
                "instructions": "Upload a clear photo/scan of your PAN card",
                "is_required": True,
                "verification_field": "pan_verified"
            }
        ]
    
    @staticmethod
    def get_professional_document_requirements(user_type: str) -> List[Dict]:
        """Get professional document requirements (for agents/builders)"""
        requirements = []
        
        # Common professional docs for both agents and builders
        common_docs = [
            {
                "document_id": "rera",
                "name": "RERA License",
                "description": "Real Estate Regulatory Authority license",
                "instructions": "Upload your RERA registration certificate",
                "is_required": True,
                "fields": ["license_number", "state", "expiry_date"],
                "verification_field": "rera_verified"
            },
            {
                "document_id": "gst",
                "name": "GST Certificate",
                "description": "Goods and Services Tax registration",
                "instructions": "Upload your GST registration certificate",
                "is_required": True,
                "fields": ["gst_number"],
                "verification_field": "gst_verified"
            }
        ]
        
        requirements.extend(common_docs)
        
        # Builder-specific documents
        if user_type == "builder":
            requirements.append({
                "document_id": "company_reg",
                "name": "Company Registration",
                "description": "Company incorporation certificate",
                "instructions": "Upload your company registration certificate",
                "is_required": True,
                "fields": ["registration_number", "company_name"],
                "verification_field": "company_reg_verified"
            })
        
        return requirements
    
    @staticmethod
    def get_all_document_requirements(user_type: str) -> List[Dict]:
        """Get all document requirements for a user type"""
        requirements = KYCService.get_basic_document_requirements()
        
        if KYCService.requires_professional_kyc(user_type):
            requirements.extend(KYCService.get_professional_document_requirements(user_type))
        
        return requirements
    
    @staticmethod
    def get_required_kyc_level(user_type: str) -> KYCLevel:
        """Get required KYC level based on user type"""
        if KYCService.requires_professional_kyc(user_type):
            return KYCLevel.PROFESSIONAL
        return KYCLevel.BASIC
    
    # ========== KYC COMPLETENESS CHECKS ==========
    
    @staticmethod
    def check_basic_kyc_completeness(kyc: KYCVerification) -> Tuple[bool, List[str]]:
        """Check if basic KYC is complete"""
        missing = []
        
        if not kyc or not kyc.aadhaar_verified or not kyc.aadhaar_document_url:
            missing.append("Aadhaar Card")
        
        if not kyc or not kyc.pan_verified or not kyc.pan_document_url:
            missing.append("PAN Card")
        
        return len(missing) == 0, missing
    
    @staticmethod
    def check_professional_kyc_completeness(professional_kyc: Optional[ProfessionalKYC], user_type: str) -> Tuple[bool, List[str]]:
        """Check if professional KYC is complete"""
        missing = []
        
        if not professional_kyc:
            return False, ["Professional KYC not started"]
        
        if not professional_kyc.rera_verified or not professional_kyc.rera_document_url:
            missing.append("RERA License")
        
        if not professional_kyc.gst_verified or not professional_kyc.gst_document_url:
            missing.append("GST Certificate")
        
        if user_type == "builder":
            if not professional_kyc.company_reg_verified or not professional_kyc.company_reg_document_url:
                missing.append("Company Registration")
        
        return len(missing) == 0, missing
    
    @staticmethod
    def check_kyc_completeness(kyc: Optional[KYCVerification], professional_kyc: Optional[ProfessionalKYC], user_type: str) -> Dict[str, Any]:
        """Check overall KYC completeness"""
        if user_type in KYCService.NON_KYC_USER_TYPES:
            return {
                "requires_kyc": False,
                "message": "Admin users don't require KYC verification"
            }
        
        required_level = KYCService.get_required_kyc_level(user_type)
        
        result = {
            "requires_kyc": True,
            "required_level": required_level.value,
            "current_level": kyc.kyc_level if kyc else "not_started",
            "is_complete": False,
            "missing_documents": [],
            "can_list_property": False,
            "can_act_as_agent": False,
            "can_act_as_builder": False
        }
        
        if not kyc:
            result["missing_documents"] = ["Aadhaar Card", "PAN Card"]
            return result
        
        # Check basic KYC
        basic_complete, basic_missing = KYCService.check_basic_kyc_completeness(kyc)
        result["missing_documents"].extend(basic_missing)
        
        # Basic KYC allows property listing
        if basic_complete:
            result["can_list_property"] = True
        
        # Check professional KYC if required
        if KYCService.requires_professional_kyc(user_type):
            prof_complete, prof_missing = KYCService.check_professional_kyc_completeness(professional_kyc, user_type)
            result["missing_documents"].extend(prof_missing)
            
            if prof_complete and basic_complete:
                result["can_act_as_agent"] = True
                if user_type == "builder":
                    result["can_act_as_builder"] = True
        
        result["is_complete"] = len(result["missing_documents"]) == 0
        
        return result
    
    @staticmethod
    def update_kyc_level(kyc: KYCVerification, professional_kyc: Optional[ProfessionalKYC], user_type: Optional[str] = None) -> str:
        
        if professional_kyc and (
            professional_kyc.rera_verified and 
            professional_kyc.gst_verified and
            (user_type != "builder" or professional_kyc.company_reg_verified)
        ):
            kyc.kyc_level = KYCLevel.PROFESSIONAL.value
        elif kyc.aadhaar_verified and kyc.pan_verified:
            kyc.kyc_level = KYCLevel.BASIC.value
        
        return kyc.kyc_level
        
    @staticmethod
    def calculate_progress_percentage(kyc: Optional[KYCVerification], professional_kyc: Optional[ProfessionalKYC], user_type: str) -> float:
        """Calculate KYC completion percentage"""
        if not kyc:
            return 0.0
        
        requirements = KYCService.get_all_document_requirements(user_type)
        
        if not requirements:
            return 0.0
        
        completed = 0
        
        # Check basic documents
        if kyc.aadhaar_verified and kyc.aadhaar_document_url:
            completed += 1
        if kyc.pan_verified and kyc.pan_document_url:
            completed += 1
        
        # Check professional documents if they exist
        if professional_kyc:
            if professional_kyc.rera_verified and professional_kyc.rera_document_url:
                completed += 1
            if professional_kyc.gst_verified and professional_kyc.gst_document_url:
                completed += 1
            if user_type == "builder" and professional_kyc.company_reg_verified and professional_kyc.company_reg_document_url:
                completed += 1
        
        return (completed / len(requirements)) * 100
    
    @staticmethod
    def can_submit_for_verification(kyc: KYCVerification, professional_kyc: Optional[ProfessionalKYC], user_type: str) -> Tuple[bool, List[str]]:
        """Check if KYC can be submitted for verification"""
        errors = []
        
        # Check basic KYC
        if not kyc.aadhaar_verified or not kyc.aadhaar_document_url:
            errors.append("Aadhaar verification with document required")
        
        if not kyc.pan_verified or not kyc.pan_document_url:
            errors.append("PAN verification with document required")
        
        # Check professional KYC if required
        if KYCService.requires_professional_kyc(user_type):
            if not professional_kyc:
                errors.append("Professional KYC not started")
            else:
                if not professional_kyc.rera_verified or not professional_kyc.rera_document_url:
                    errors.append("RERA verification required")
                if not professional_kyc.gst_verified or not professional_kyc.gst_document_url:
                    errors.append("GST verification required")
                if user_type == "builder":
                    if not professional_kyc.company_reg_verified or not professional_kyc.company_reg_document_url:
                        errors.append("Company registration required")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def get_user_permissions(user: User, kyc: Optional[KYCVerification] = None, professional_kyc: Optional[ProfessionalKYC] = None) -> Dict[str, Any]:
        """Get comprehensive permissions for a user"""
        if user.user_type in KYCService.NON_KYC_USER_TYPES:
            return {
                "is_admin": True,
                "requires_kyc": False,
                "permissions": ["full_access"],
                "dashboard_access": ["admin_dashboard"],
                "can_approve_kyc": True,
                "can_manage_users": True,
                "can_manage_listings": True
            }
        
        permissions = {
            "is_admin": False,
            "requires_kyc": True,
            "basic_permissions": ["browse_properties", "save_searches"],
            "kyc_permissions": [],
            "dashboard_access": ["user_dashboard"],
            "can_approve_kyc": False,
            "can_manage_users": False,
            "can_manage_listings": False
        }
        
        if not kyc:
            return permissions
        
        # Basic KYC permissions
        if kyc.aadhaar_verified and kyc.pan_verified and kyc.aadhaar_document_url and kyc.pan_document_url:
            permissions["kyc_permissions"].extend(["contact_sellers", "list_properties"])
            permissions["can_manage_listings"] = True
            permissions["dashboard_access"].append("seller_dashboard")
        
        # Professional KYC permissions
        if professional_kyc:
            if professional_kyc.rera_verified and professional_kyc.gst_verified:
                permissions["kyc_permissions"].append("act_as_agent")
                if user.user_type == "agent":
                    permissions["dashboard_access"].append("agent_dashboard")
                elif user.user_type == "builder":
                    permissions["dashboard_access"].append("builder_dashboard")
        
        permissions["all_permissions"] = permissions["basic_permissions"] + permissions["kyc_permissions"]
        
        return permissions