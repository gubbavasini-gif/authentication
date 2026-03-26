from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.agent_profile import AgentProfile
from app.models.lead_bids import LeadBids


async def calculate_trust_score_by_user(db: AsyncSession, user_id):

    result = await db.execute(
        select(AgentProfile).where(AgentProfile.user_id == user_id)
    )

    agent = result.scalars().first()

    if not agent:
        return None

    return await build_trust_score_response(db, agent)


async def calculate_trust_score_by_profile(db: AsyncSession, profile_id):

    result = await db.execute(
        select(AgentProfile).where(AgentProfile.id == profile_id)
    )

    agent = result.scalars().first()

    if not agent:
        return None

    return await build_trust_score_response(db, agent)


async def build_trust_score_response(db: AsyncSession, agent):

    bids = await db.execute(
        select(LeadBids).where(LeadBids.agent_user_id == agent.user_id)
    )

    bids_list = bids.scalars().all()
    total_bids = len(bids_list)

    converted = len([b for b in bids_list if b.is_winner])

    conversion_rate = (converted / total_bids) * 100 if total_bids else 0

    badge_bonus = 0

    if agent.badges:
        if "TOP_RATED_AGENT" in agent.badges:
            badge_bonus += 10

        if "VERIFIED_AGENT" in agent.badges:
            badge_bonus += 5

        if "TRUSTED_AGENT" in agent.badges:
            badge_bonus += 5

    trust_score = (
        (float(agent.average_rating or 0) * 10 * 0.40) +
        (float(agent.response_rate_percentage or 0) * 0.30) +
        (conversion_rate * 0.20) +
        (badge_bonus * 0.10)
    )

    return {
        "agent_id": agent.id,
        "average_rating": float(agent.average_rating or 0),
        "response_rate": float(agent.response_rate_percentage or 0),
        "conversion_rate": round(conversion_rate, 2),
        "badges": agent.badges or [],
        "is_active": agent.is_active,
        "trust_score": round(trust_score, 2)                                                                                                                                                                
    }
