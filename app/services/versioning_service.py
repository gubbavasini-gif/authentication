from pathlib import Path
import asyncio
import hashlib
from uuid import UUID

from sqlalchemy import select
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agreement import Agreement
from app.models.agreement_version import AgreementVersion
from app.models.users import User
from app.services.audit_service import AuditService
from app.utils.document_generator import generate_docx, generate_pdf


class VersioningService:

    @staticmethod
    async def update_and_version(
        db: AsyncSession,
        agreement_id: UUID,
        update_data,
        current_user: User
    ):

        # Lock agreement row
        result = await db.execute(
            select(Agreement)
            .where(Agreement.id == agreement_id)
            .with_for_update()
        )

        agreement = result.scalar_one_or_none()

        if not agreement:
            raise HTTPException(404, "Agreement not found")

        # Authorization
        if current_user.user_type != "ADMIN":
            if current_user.id not in [
                agreement.buyer_user_id,
                agreement.seller_user_id
            ]:
                raise HTTPException(403, "Access denied")

        # Prevent editing signed agreements
        if agreement.status in ["PARTIALLY_SIGNED", "SIGNED"]:
            raise HTTPException(
                status_code=400,
                detail="Signed agreements cannot be modified"
            )

        # Save previous version if not stored
        result = await db.execute(
            select(AgreementVersion).where(
                AgreementVersion.agreement_id == agreement.id,
                AgreementVersion.version_number == agreement.version
            )
        )

        existing_version = result.scalar_one_or_none()

        if not existing_version and agreement.docx_path and agreement.pdf_path:

            version_record = AgreementVersion(
                agreement_id=agreement.id,
                version_number=agreement.version,
                docx_path=agreement.docx_path,
                pdf_path=agreement.pdf_path
            )

            db.add(version_record)

        # Apply updates
        if hasattr(update_data, "model_dump"):
            update_dict = update_data.model_dump(exclude_unset=True)
        else:
            update_dict = dict(update_data)

        for field, value in update_dict.items():
            if hasattr(agreement, field):
                setattr(agreement, field, value)

        # Increment version
        agreement.version += 1
        new_version = agreement.version

        # Storage path
        folder = Path(f"storage/agreements/{agreement.id}")
        folder.mkdir(parents=True, exist_ok=True)

        new_docx = folder / f"agreement_{agreement.id}_v{new_version}.docx"
        new_pdf = folder / f"agreement_{agreement.id}_v{new_version}.pdf"

        # Generate documents
        content = f"""
Agreement Version {new_version}

Agreement ID: {agreement.id}
Buyer User ID: {agreement.buyer_user_id}
Seller User ID: {agreement.seller_user_id}
Property ID: {agreement.property_id}
Total Price: {agreement.total_price}
Token Amount: {agreement.token_amount}
State: {agreement.state}
Status: {agreement.status}
"""

        await asyncio.to_thread(generate_docx, content, str(new_docx))
        await asyncio.to_thread(generate_pdf, content, str(new_pdf))

        # Hash PDF safely
        def compute_hash(path):
            with open(path, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()

        sha256_hash = await asyncio.to_thread(compute_hash, new_pdf)

        # Store new version
        version_record = AgreementVersion(
            agreement_id=agreement.id,
            version_number=new_version,
            docx_path=str(new_docx),
            pdf_path=str(new_pdf),
            file_hash=sha256_hash
        )

        db.add(version_record)

        agreement.docx_path = str(new_docx)
        agreement.pdf_path = str(new_pdf)

        # Audit log
        await AuditService.log(
            db=db,
            agreement_id=agreement.id,
            action="VERSION_UPDATED"
        )

        await db.commit()

        await db.refresh(agreement)

        return agreement