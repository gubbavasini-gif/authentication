
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException,status
from datetime import date, datetime, time
from app.core.database import get_db
from app.utils.security import get_current_user
from datetime import date
from app.services.performance_service import calculate_performance,calculate_performance_by_range,monthly_performance,daily_performance,performance_summary,leaderboard
from app.schemas.performance import AgentPerformanceSchema
from app.models.users import User


router = APIRouter(prefix="/performance", tags=["Performance Analytics"])

async def get_current_agent(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.user_type != "agent":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agents can access this resource"
        )

    return current_user


@router.get("/me", response_model=AgentPerformanceSchema)
async def get_my_performance(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_agent)
):
    return await calculate_performance(db, current_user.id)



@router.get("/me/range")
async def performance_by_date_range(
    from_date: date,
    to_date: date,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_agent)
):

    # Validation: from_date must be before or equal to to_date
    if from_date > to_date:
        raise HTTPException(
            status_code=400,
            detail="from_date cannot be greater than to_date"
        )

    # Convert to full day timestamps
    from_dt = datetime.combine(from_date, time.min)
    to_dt = datetime.combine(to_date, time.max)

    return await calculate_performance_by_range(
        db, current_user.id, from_dt, to_dt
    )


@router.get("/me/monthly")
async def get_monthly_performance(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_agent)
):
    return await monthly_performance(db, current_user.id)

@router.get("/me/daily")
async def get_daily_performance(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_agent)
):
    return await daily_performance(db, current_user.id)

@router.get("/me/summary")
async def get_summary(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_agent)
):
    return await performance_summary(db, current_user.id)

@router.get("/leaderboard")
async def get_leaderboard(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_agent)
):
    return await leaderboard(db)
