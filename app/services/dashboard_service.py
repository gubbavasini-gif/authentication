from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, desc

from app.models.users import User
from app.models.agent_reviews import AgentReviews
from app.models.leads import Leads
from app.models.lead_bids import LeadBids


async def get_agent_dashboard(db: AsyncSession, user_id):

    # ---------------------------------------------------
    # GET AGENT USER
    # ---------------------------------------------------

    result = await db.execute(
        select(User).where(User.id == user_id)
    )

    agent = result.scalars().first()

    if not agent:
        return None


    # ---------------------------------------------------
    # PERFORMANCE METRICS
    # ---------------------------------------------------

    total_leads = await db.execute(
        select(func.count()).select_from(Leads)
        .where(Leads.awarded_to_agent_id == user_id)
    )

    responded = await db.execute(
        select(func.count()).select_from(LeadBids)
        .where(LeadBids.agent_user_id == user_id)
    )

    converted = await db.execute(
        select(func.count()).select_from(LeadBids)
        .where(
            LeadBids.agent_user_id == user_id,
            LeadBids.is_winner == True
        )
    )

    total = total_leads.scalar() or 0
    responded_count = responded.scalar() or 0
    converted_count = converted.scalar() or 0

    performance = {
        "total_assigned_leads": total,
        "responded_leads": responded_count,
        "converted_leads": converted_count,
        "response_rate": round((responded_count / total) * 100, 2) if total else 0,
        "conversion_rate": round((converted_count / responded_count) * 100, 2) if responded_count else 0
    }


    # ---------------------------------------------------
    # RECENT REVIEWS
    # ---------------------------------------------------

    review_query = await db.execute(
        select(AgentReviews)
        .where(AgentReviews.agent_id == user_id)
        .order_by(desc(AgentReviews.created_at))
        .limit(5)
    )

    reviews = review_query.scalars().all()

    recent_reviews = [
        {
            "reviewer": r.reviewer_user_id,
            "rating": float(r.overall_rating),
            "review_title": r.review_title,
            "review_text": r.review_text,
            "created_at": r.created_at
        }
        for r in reviews
    ]


    # ---------------------------------------------------
    # PROFILE SUMMARY (FROM USERS TABLE)
    # ---------------------------------------------------

    profile_info = {
        "agent_id": agent.id,
        "name": agent.full_name,
        "company_name": agent.company_name if hasattr(agent, "company_name") else None,
        "is_active": agent.is_active,
        "average_rating": agent.average_rating or 0,
        "total_reviews": agent.total_reviews or 0,
        "total_deals_closed": agent.total_deals_closed or 0
    }


    # ---------------------------------------------------
    # FINAL RESPONSE
    # ---------------------------------------------------

    return {
        "profile": profile_info,
        "performance": performance,
        "recent_reviews": recent_reviews
    }