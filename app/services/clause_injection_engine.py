from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.clause import Clause
from app.utils.enums import ClauseType


class ClauseInjectionEngine:

    @staticmethod
    def inject(db: Session, state: str, agreement_data: dict):

        clauses = (
            db.query(Clause)
            .filter(
                Clause.state == state,
                Clause.is_active == True
            )
            .order_by(Clause.priority.asc())
            .all()
        )

        if not clauses:
            raise HTTPException(
                status_code=404,
                detail=f"No active clauses found for state '{state}'"
            )

        final_clauses = []

        for clause in clauses:

            if not ClauseInjectionEngine.should_include(clause, agreement_data):
                continue

            if clause.is_required:
                ClauseInjectionEngine.validate_required(clause, agreement_data)

            clause_text = ClauseInjectionEngine.replace_placeholders(
                clause,
                agreement_data
            )

            final_clauses.append(clause_text)

        return "\n\n".join(final_clauses)

    # ---------------------------------------
    # Condition Engine
    # ---------------------------------------
    @staticmethod
    def should_include(clause: Clause, data: dict):

        clause_type = clause.clause_type

        if clause_type == ClauseType.GENERAL:
            return True

        if clause_type == ClauseType.TOKEN:
            return data.get("token_amount", 0) > 0

        if clause_type == ClauseType.POSSESSION:
            return data.get("possession_date") is not None

        if clause_type == ClauseType.PAYMENT_SCHEDULE:
            return bool(data.get("payment_schedule"))

        if clause_type == ClauseType.PENALTY:
            return data.get("penalty_percentage") is not None

        if clause_type == ClauseType.DISPUTE:
            return True

        return False

    # ---------------------------------------
    # Required Field Validation
    # ---------------------------------------
    @staticmethod
    def validate_required(clause: Clause, data: dict):

        clause_type = clause.clause_type

        if clause_type == ClauseType.POSSESSION and not data.get("possession_date"):
            raise HTTPException(400, "Possession date is required")

        if clause_type == ClauseType.PAYMENT_SCHEDULE and not data.get("payment_schedule"):
            raise HTTPException(400, "Payment schedule is required")

        if clause_type == ClauseType.PENALTY and not data.get("penalty_percentage"):
            raise HTTPException(400, "Penalty percentage is required")

    # ---------------------------------------
    # Placeholder Replacement Engine
    # ---------------------------------------
    @staticmethod
    def replace_placeholders(clause: Clause, data: dict):

        clause_text = clause.clause_text

        replacements = {
            "{{token_amount}}": str(data.get("token_amount", "")),
            "{{possession_date}}": str(data.get("possession_date", "")),
            "{{penalty_percentage}}": str(data.get("penalty_percentage", "")),
            "{{dispute_jurisdiction}}": data.get(
                "dispute_jurisdiction",
                data.get("state", "").title()
            )
        }

        for key, value in replacements.items():
            clause_text = clause_text.replace(key, value)

        # Payment Schedule
        if clause.clause_type == ClauseType.PAYMENT_SCHEDULE:

            schedule = data.get("payment_schedule", [])

            if not isinstance(schedule, list):
                raise HTTPException(400, "Payment schedule must be a list")

            schedule_text = ""

            for index, item in enumerate(schedule, start=1):

                amount = item.get("amount")
                due_date = item.get("due_date")

                if amount is None or due_date is None:
                    raise HTTPException(400, "Invalid payment schedule format")

                schedule_text += f"{index}. ₹{amount} on {due_date}\n"

            clause_text = clause_text.replace(
                "{{payment_schedule}}",
                schedule_text.strip()
            )

        return clause_text