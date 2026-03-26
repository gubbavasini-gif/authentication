from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pathlib import Path
import asyncio
from datetime import datetime

from app.models.agreement import Agreement
from app.models.users import User
from app.models.property import Property
from app.schemas.agreement import AgreementCreate
from app.services.clause_injection_engine import ClauseInjectionEngine
from app.utils.document_generator import generate_docx, generate_pdf


class AgreementGenerationService:

    @staticmethod
    async def generate_agreement(db: AsyncSession, agreement_data: AgreementCreate):

        data = agreement_data.model_dump()

        # 🔹 Validate state
        input_state = data["state"].strip().lower()

        if input_state == "telangana":
            db_state = "telangana"
            template_file = "telangana_template.txt"
        elif input_state == "andhra_pradesh":
            db_state = "andhra_pradesh"
            template_file = "andhra_pradesh_template.txt"
        else:
            raise ValueError("State must be either 'telangana' or 'andhra_pradesh'")

        # 🔹 Fetch Buyer
        buyer_result = await db.execute(
            select(User).where(User.id == data["buyer_user_id"])
        )
        buyer = buyer_result.scalar_one_or_none()
        if not buyer:
            raise ValueError("Buyer not found")

        # 🔹 Fetch Seller
        seller_result = await db.execute(
            select(User).where(User.id == data["seller_user_id"])
        )
        seller = seller_result.scalar_one_or_none()
        if not seller:
            raise ValueError("Seller not found")

        # 🔹 Fetch Property
        property_result = await db.execute(
            select(Property).where(Property.id == data["property_id"])
        )
        property_obj = property_result.scalar_one_or_none()
        if not property_obj:
            raise ValueError("Property not found")

        # 🔹 Load template
        template_path = Path("app/templates") / template_file
        if not template_path.exists():
            raise FileNotFoundError(f"Template not found at {template_path}")

        template_content = template_path.read_text(encoding="utf-8")

        # 🔹 Inject dynamic clauses
        dynamic_clauses = await ClauseInjectionEngine.inject(
            db=db,
            state=db_state,
            agreement_data=data
        )

        # 🔹 Replace placeholders
        replacements = {
            "{{date}}": datetime.now().strftime("%d-%m-%Y"),
            "{{buyer_name}}": buyer.full_name,
            "{{seller_name}}": seller.full_name,
            "{{property_address}}": property_obj.address,
            "{{total_price}}": str(data["total_price"]),
            "{{token_amount}}": str(data["token_amount"]),
            "{{dynamic_clauses}}": dynamic_clauses
        }

        final_content = template_content

        for key, value in replacements.items():
            final_content = final_content.replace(key, value)

        if "{{" in final_content:
            raise ValueError("Unresolved placeholders found in template")

        # 🔹 Create agreement record
        agreement = Agreement(
            buyer_user_id=data["buyer_user_id"],
            seller_user_id=data["seller_user_id"],
            property_id=data["property_id"],
            total_price=data["total_price"],
            token_amount=data["token_amount"],
            state=db_state,
            version=1,
            status="DRAFT"
        )

        db.add(agreement)
        await db.flush()

        # 🔹 Create storage
        folder = Path(f"storage/agreements/{agreement.id}")
        folder.mkdir(parents=True, exist_ok=True)

        docx_path = folder / f"agreement_{agreement.id}_v1.docx"
        pdf_path = folder / f"agreement_{agreement.id}_v1.pdf"

        await asyncio.to_thread(generate_docx, final_content, str(docx_path))
        await asyncio.to_thread(generate_pdf, final_content, str(pdf_path))

        agreement.docx_path = str(docx_path)
        agreement.pdf_path = str(pdf_path)

        await db.commit()
        await db.refresh(agreement)

        return agreement