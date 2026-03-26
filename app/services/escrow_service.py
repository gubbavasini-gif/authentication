from fastapi import HTTPException, status

from app.models.escrow import EscrowTransaction
from app.utils.enums import EscrowStatus
from app.utils.state_machine import ALLOWED_TRANSITIONS


class EscrowService:

    @staticmethod
    async def transition(
        escrow: EscrowTransaction,
        new_status: EscrowStatus
    ):
        """
        Handles safe escrow state transitions.

        Notes:
        - Does NOT commit DB changes.
        - Router or higher service layer should commit.
        """

        try:
            current_status = EscrowStatus(escrow.status)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid escrow status '{escrow.status}'"
            )

        allowed_transitions = ALLOWED_TRANSITIONS.get(current_status, [])

        if new_status not in allowed_transitions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid transition: {current_status.value} → {new_status.value}"
            )

        # Prevent changes if escrow is under dispute
        if escrow.is_disputed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Escrow is under dispute and cannot change state"
            )

        escrow.status = new_status.value

        return escrow