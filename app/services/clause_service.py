from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.clause import Clause
from app.models.users import User
from app.schemas.clause import ClauseCreate


class ClauseService:

    # -------------------------------
    # Create Clause (Admin only)
    # -------------------------------
    @staticmethod
    async def create_clause(
        db: AsyncSession,
        clause_data: ClauseCreate,
        current_user: User
    ):

        if current_user.user_type != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admin can create clauses"
            )

        data = clause_data.model_dump()

        # Normalize state
        data["state"] = data["state"].lower()

        clause = Clause(**data)

        db.add(clause)

        await db.commit()
        await db.refresh(clause)

        return clause

    # -------------------------------
    # Get All Clauses
    # -------------------------------
    @staticmethod
    async def get_all_clauses(db: AsyncSession):

        result = await db.execute(select(Clause))

        return result.scalars().all()

    # -------------------------------
    # Get Clauses by State
    # -------------------------------
    @staticmethod
    async def get_clauses_by_state(
        db: AsyncSession,
        state: str
    ):

        result = await db.execute(
            select(Clause).where(
                Clause.state == state.lower()
            )
        )

        return result.scalars().all()

    # -------------------------------
    # Get Clause By ID
    # -------------------------------
    @staticmethod
    async def get_clause_by_id(
        db: AsyncSession,
        clause_id: UUID
    ):

        result = await db.execute(
            select(Clause).where(
                Clause.id == clause_id
            )
        )

        clause = result.scalar_one_or_none()

        if not clause:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clause not found"
            )

        return clause

    # -------------------------------
    # Update Clause (Admin only)
    # -------------------------------
    @staticmethod
    async def update_clause(
        db: AsyncSession,
        clause_id: UUID,
        clause_data: ClauseCreate,
        current_user: User
    ):

        if current_user.user_type != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admin can update clauses"
            )

        clause = await ClauseService.get_clause_by_id(db, clause_id)

        update_data = clause_data.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(clause, key, value)

        await db.commit()
        await db.refresh(clause)

        return clause

    # -------------------------------
    # Activate / Deactivate Clause
    # -------------------------------
    @staticmethod
    async def update_clause_status(
        db: AsyncSession,
        clause_id: UUID,
        is_active: bool,
        current_user: User
    ):

        if current_user.user_type != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admin can change clause status"
            )

        clause = await ClauseService.get_clause_by_id(db, clause_id)

        clause.is_active = is_active

        await db.commit()
        await db.refresh(clause)

        return clause

    # -------------------------------
    # Delete Clause (Admin only)
    # -------------------------------
    @staticmethod
    async def delete_clause(
        db: AsyncSession,
        clause_id: UUID,
        current_user: User
    ):

        if current_user.user_type != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admin can delete clauses"
            )

        clause = await ClauseService.get_clause_by_id(db, clause_id)

        await db.delete(clause)

        await db.commit()

        return True