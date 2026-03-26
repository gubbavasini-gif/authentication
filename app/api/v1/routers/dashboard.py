from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.dashboard_service import get_agent_dashboard
from app.schemas.dashboard import DashboardSchema


router = APIRouter(
    prefix="/agents/dashboard",
    tags=["Agent Dashboard"]
)


# ---------- AGENT ROLE CHECK ----------
async def get_current_agent(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.user_type != "agent":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agents can access this resource"
        )

    return current_user


# ---------- DASHBOARD ----------
@router.get("/", response_model=DashboardSchema)
async def dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_agent)
):

    data = await get_agent_dashboard(db, current_user.id)

    if not data:
        raise HTTPException(
            status_code=404,
            detail="Agent profile not found"
        )

    return data