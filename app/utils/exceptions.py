from fastapi import HTTPException


class InvalidStateTransition(HTTPException):
    def __init__(self):
        super().__init__(status_code=400, detail="Invalid state transition")


class EscrowLockedException(HTTPException):
    def __init__(self):
        super().__init__(status_code=400, detail="Escrow is locked due to dispute")
