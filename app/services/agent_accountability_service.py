from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from datetime import datetime

from app.models.users import User
from app.models.agent_reviews import AgentReviews
from app.models.leads import Leads
from app.models.lead_bids import LeadBids


async def sync_agent_profile_metrics(db: AsyncSession, agent_id):
    """
    Sync agent metrics:
    - Ratings
    - Reviews count
    - Performance metrics
    - Badges
    """

    # ---------- RATINGS & REVIEWS ----------
    review_result = await db.execute(
        select(
            func.count(AgentReviews.id),
            func.avg(AgentReviews.overall_rating)
        ).where(AgentReviews.agent_id == agent_id)
    )

    total_reviews, avg_rating = review_result.first()

    total_reviews = total_reviews or 0
    avg_rating = float(avg_rating or 0)

    # ---------- PERFORMANCE METRICS ----------
    total_leads_result = await db.execute(
        select(func.count(Leads.id)).where(
            Leads.awarded_to_agent_id == agent_id
        )
    )

    responded_result = await db.execute(
        select(func.count(LeadBids.id)).where(
            LeadBids.agent_user_id == agent_id
        )
    )

    converted_result = await db.execute(
        select(func.count(LeadBids.id)).where(
            LeadBids.agent_user_id == agent_id,
            LeadBids.is_winner == True
        )
    )

    total_leads_count = total_leads_result.scalar() or 0
    responded_count = responded_result.scalar() or 0
    converted_count = converted_result.scalar() or 0

    response_rate = (
        (responded_count / total_leads_count) * 100
        if total_leads_count else 0
    )

    # ---------- FETCH AGENT USER ----------
    user_result = await db.execute(
        select(User).where(User.id == agent_id)
    )

    agent = user_result.scalars().first()

    if not agent:
        return False

    # ---------- UPDATE METRICS ----------
    agent.average_rating = round(avg_rating, 2)
    agent.total_reviews = total_reviews

    agent.response_rate_percentage = round(response_rate, 2)
    agent.total_deals_closed = converted_count

    # ---------- BADGES LOGIC ----------
    # badges = []

    # if agent.average_rating and agent.average_rating >= 4.5:
    #     badges.append("TOP_RATED_AGENT")

    # if agent.is_active:
    #     badges.append("VERIFIED_AGENT")

    # if agent.total_deals_closed and agent.total_deals_closed >= 10:
    #     badges.append("TRUSTED_AGENT")

    # agent.badges = badges
    # agent.is_top_rated = "TOP_RATED_AGENT" in badges

    # ---------- ACCOUNTABILITY RULE ----------
    if agent.average_rating and agent.average_rating < 3:
        agent.is_active = False

    agent.updated_at = datetime.utcnow()

    await db.commit()

    return True