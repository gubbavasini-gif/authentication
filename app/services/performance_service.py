from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import extract

from app.models.leads import Leads
from app.models.lead_bids import LeadBids

from app.services.agent_accountability_service import sync_agent_profile_metrics


async def calculate_performance(db: AsyncSession, agent_id):

    total_query = await db.execute(
        select(Leads).where(Leads.awarded_to_agent_id == agent_id)
    )
    total_assigned = len(total_query.scalars().all())

    responded_query = await db.execute(
        select(LeadBids).where(LeadBids.agent_user_id == agent_id)
    )
    responded = len(responded_query.scalars().all())

    converted_query = await db.execute(
        select(LeadBids).where(
            LeadBids.agent_user_id == agent_id,
            LeadBids.is_winner == True
        )
    )
    converted = len(converted_query.scalars().all())

    response_rate = (
        min((responded / total_assigned) * 100, 100)
        if total_assigned > 0 else 0
    )

    conversion_rate = (
        (converted / responded) * 100
        if responded > 0 else 0
    )

    await sync_agent_profile_metrics(db, agent_id)

    return {
        "total_assigned_leads": total_assigned,
        "responded_leads": responded,
        "converted_leads": converted,
        "response_rate": round(response_rate, 2),
        "conversion_rate": round(conversion_rate, 2)
    }

async def calculate_performance_by_range(db: AsyncSession, agent_id, from_date, to_date):

    total_query = await db.execute(
        select(Leads).where(
            Leads.awarded_to_agent_id == agent_id,
            Leads.created_at >= from_date,
            Leads.created_at <= to_date
        )
    )
    total = len(total_query.scalars().all())

    responded_query = await db.execute(
        select(LeadBids).where(
            LeadBids.agent_user_id == agent_id,
            LeadBids.created_at >= from_date,
            LeadBids.created_at <= to_date
        )
    )
    responded = len(responded_query.scalars().all())

    converted_query = await db.execute(
        select(LeadBids).where(
            LeadBids.agent_user_id == agent_id,
            LeadBids.is_winner == True,
            LeadBids.created_at >= from_date,
            LeadBids.created_at <= to_date
        )
    )
    converted = len(converted_query.scalars().all())

    # ---- Unified Sync ----
    await sync_agent_profile_metrics(db, agent_id)
    # ----------------------

    return {
        "total_assigned_leads": total,
        "responded_leads": responded,
        "converted_leads": converted,
        "response_rate": round((responded / total) * 100, 2) if total else 0,
        "conversion_rate": round((converted / responded) * 100, 2) if responded else 0
    }


async def monthly_performance(db: AsyncSession, agent_id):

    result = []

    for month in range(1, 13):

        total = await db.execute(
            select(Leads).where(
                Leads.awarded_to_agent_id == agent_id,
                extract("month", Leads.created_at) == month
            )
        )

        responded = await db.execute(
            select(LeadBids).where(
                LeadBids.agent_user_id == agent_id,
                extract("month", LeadBids.created_at) == month
            )
        )

        converted = await db.execute(
            select(LeadBids).where(
                LeadBids.agent_user_id == agent_id,
                LeadBids.is_winner == True,
                extract("month", LeadBids.created_at) == month
            )
        )

        result.append({
            "month": f"Month-{month}",
            "assigned": len(total.scalars().all()),
            "responded": len(responded.scalars().all()),
            "converted": len(converted.scalars().all())
        })

    # ---- Unified Sync ----
    await sync_agent_profile_metrics(db, agent_id)
    # ----------------------

    return result


async def daily_performance(db: AsyncSession, agent_id):

    result = []

    for day in range(1, 31):

        total = await db.execute(
            select(Leads).where(
                Leads.awarded_to_agent_id == agent_id,
                extract("day", Leads.created_at) == day
            )
        )

        responded = await db.execute(
            select(LeadBids).where(
                LeadBids.agent_user_id == agent_id,
                extract("day", LeadBids.created_at) == day
            )
        )

        converted = await db.execute(
            select(LeadBids).where(
                LeadBids.agent_user_id == agent_id,
                LeadBids.is_winner == True,
                extract("day", LeadBids.created_at) == day
            )
        )

        result.append({
            "day": day,
            "assigned": len(total.scalars().all()),
            "responded": len(responded.scalars().all()),
            "converted": len(converted.scalars().all())
        })

    # ---- Unified Sync ----
    await sync_agent_profile_metrics(db, agent_id)
    # ----------------------

    return result


async def performance_summary(db: AsyncSession, agent_id):

    total_leads = await db.execute(
        select(Leads).where(Leads.awarded_to_agent_id == agent_id)
    )

    total_bids = await db.execute(
        select(LeadBids).where(LeadBids.agent_user_id == agent_id)
    )

    won_bids = await db.execute(
        select(LeadBids).where(
            LeadBids.agent_user_id == agent_id,
            LeadBids.is_winner == True
        )
    )

    # ---- Unified Sync ----
    await sync_agent_profile_metrics(db, agent_id)
    # ----------------------

    return {
        "total_leads": len(total_leads.scalars().all()),
        "total_responses": len(total_bids.scalars().all()),
        "total_conversions": len(won_bids.scalars().all())
    }


async def leaderboard(db: AsyncSession):

    result = await db.execute(
        select(LeadBids.agent_user_id, LeadBids.is_winner)
    )

    data = result.all()

    leaderboard = {}

    for agent, winner in data:
        if agent not in leaderboard:
            leaderboard[agent] = {"converted": 0, "responses": 0}

        leaderboard[agent]["responses"] += 1

        if winner:
            leaderboard[agent]["converted"] += 1

    final = []

    for agent, stats in leaderboard.items():
        responses = stats["responses"]
        converted = stats["converted"]

        final.append({
            "agent_id": str(agent),
            "converted_leads": converted,
            "response_rate": round((responses / responses) * 100, 2),
            "conversion_rate": round((converted / responses) * 100, 2) if responses else 0
        })

    return sorted(final, key=lambda x: x["converted_leads"], reverse=True)








