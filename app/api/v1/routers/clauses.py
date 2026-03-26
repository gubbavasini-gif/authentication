from uuid import UUID
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.clause import ClauseCreate, ClauseResponse
from app.services.clause_service import ClauseService

from app.utils.security import get_current_user
from app.models.users import User

router = APIRouter(
    prefix="/clauses"
)

# ==========================
# CREATE CLAUSE (ADMIN ONLY)
# ==========================
@router.post("/", response_model=ClauseResponse)
async def create_clause(
    clause: ClauseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return await ClauseService.create_clause(
        db=db,
        clause_data=clause,
        current_user=current_user
    )


# ==========================
# GET ALL CLAUSES
# ==========================
@router.get("/", response_model=List[ClauseResponse])
async def get_clauses(
    state: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if state:
        return await ClauseService.get_clauses_by_state(db, state)

    return await ClauseService.get_all_clauses(db)


# ==========================
# GET CLAUSE BY ID
# ==========================
@router.get("/{clause_id}", response_model=ClauseResponse)
async def get_clause(
    clause_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return await ClauseService.get_clause_by_id(db, clause_id)


# ==========================
# UPDATE CLAUSE (ADMIN ONLY)
# ==========================
@router.put("/{clause_id}", response_model=ClauseResponse)
async def update_clause(
    clause_id: UUID,
    clause_data: ClauseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return await ClauseService.update_clause(
        db=db,
        clause_id=clause_id,
        clause_data=clause_data,
        current_user=current_user
    )


# ==========================
# ACTIVATE / DEACTIVATE CLAUSE
# ==========================
@router.patch("/{clause_id}/status", response_model=ClauseResponse)
async def update_clause_status(
    clause_id: UUID,
    is_active: bool = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return await ClauseService.update_clause_status(
        db=db,
        clause_id=clause_id,
        is_active=is_active,
        current_user=current_user
    )


# ==========================
# DELETE CLAUSE (ADMIN ONLY)
# ==========================
@router.delete("/{clause_id}")
async def delete_clause(
    clause_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    await ClauseService.delete_clause(
        db=db,
        clause_id=clause_id,
        current_user=current_user
    )

    return {"message": "Clause deleted successfully"}