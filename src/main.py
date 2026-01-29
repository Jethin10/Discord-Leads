"""DC-Intel FastAPI Application."""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from loguru import logger
from sqlalchemy import select, desc

from src.config import get_settings
from src.database import init_db, AsyncSessionLocal, DiscordServer, LeadStatus
from src.workers.scheduler import scheduler
from src.workers.pipeline import DCIntelPipeline, run_pipeline, run_daily_digest


# --- Pydantic Models ---

class ServerResponse(BaseModel):
    """Server data response model."""
    id: int
    name: str
    members: int
    niche: Optional[str]
    source: str
    invite_link: str
    lead_score: float
    lead_status: str
    pain_points: Optional[List[str]]
    suggested_bots: Optional[List[str]]
    discovered_at: datetime

    class Config:
        from_attributes = True


class StatsResponse(BaseModel):
    """Statistics response model."""
    total_servers: int
    hot_leads: int
    warm_leads: int
    sources: dict


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    scheduled_jobs: list


class TriggerResponse(BaseModel):
    """Pipeline trigger response."""
    message: str
    status: str


# --- Lifespan ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("🚀 Starting DC-Intel...")
    await init_db()
    scheduler.start()
    yield
    # Shutdown
    logger.info("🛑 Shutting down DC-Intel...")
    scheduler.stop()


# --- App ---

app = FastAPI(
    title="DC-Intel",
    description="Discord Client Intelligence System - Automated lead generation for Discord bot developers",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Routes ---

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        scheduled_jobs=scheduler.get_jobs(),
    )


@app.get("/stats", response_model=StatsResponse)
async def get_stats():
    """Get current statistics."""
    async with AsyncSessionLocal() as session:
        # Total servers
        total_result = await session.execute(select(DiscordServer))
        all_servers = total_result.scalars().all()
        
        # Count by status
        hot_count = sum(1 for s in all_servers if s.lead_status == LeadStatus.HOT.value)
        warm_count = sum(1 for s in all_servers if s.lead_status == LeadStatus.WARM.value)
        
        # Count by source
        sources = {}
        for server in all_servers:
            sources[server.source] = sources.get(server.source, 0) + 1
        
        return StatsResponse(
            total_servers=len(all_servers),
            hot_leads=hot_count,
            warm_leads=warm_count,
            sources=sources,
        )


@app.get("/leads", response_model=List[ServerResponse])
async def get_leads(
    status: Optional[str] = Query(None, description="Filter by status: HOT, WARM, IGNORE"),
    source: Optional[str] = Query(None, description="Filter by source"),
    limit: int = Query(50, le=100, description="Max results"),
    offset: int = Query(0, description="Offset for pagination"),
):
    """Get discovered leads with optional filters."""
    async with AsyncSessionLocal() as session:
        query = select(DiscordServer).order_by(desc(DiscordServer.lead_score))
        
        if status:
            query = query.where(DiscordServer.lead_status == status.upper())
        if source:
            query = query.where(DiscordServer.source == source)
        
        query = query.offset(offset).limit(limit)
        
        result = await session.execute(query)
        servers = result.scalars().all()
        
        return [ServerResponse.model_validate(s) for s in servers]


@app.get("/leads/{lead_id}", response_model=dict)
async def get_lead_detail(lead_id: int):
    """Get detailed information about a specific lead."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(DiscordServer).where(DiscordServer.id == lead_id)
        )
        server = result.scalar_one_or_none()
        
        if not server:
            raise HTTPException(status_code=404, detail="Lead not found")
        
        return {
            "id": server.id,
            "name": server.name,
            "members": server.members,
            "niche": server.niche,
            "source": server.source,
            "invite_link": server.invite_link,
            "lead_score": server.lead_score,
            "lead_status": server.lead_status,
            "pain_points": server.pain_points,
            "suggested_bots": server.suggested_bots,
            "automation_need_score": server.automation_need_score,
            "payment_likelihood": server.payment_likelihood,
            "analysis": server.analysis_raw,
            "discovered_at": server.discovered_at,
            "last_updated": server.last_updated,
        }


@app.post("/trigger/discovery", response_model=TriggerResponse)
async def trigger_discovery(
    background_tasks: BackgroundTasks,
    keywords: Optional[List[str]] = Query(None, description="Custom keywords to search"),
):
    """Manually trigger the discovery pipeline."""
    background_tasks.add_task(run_pipeline, keywords)
    return TriggerResponse(
        message="Discovery pipeline triggered",
        status="started",
    )


@app.post("/trigger/digest", response_model=TriggerResponse)
async def trigger_digest(background_tasks: BackgroundTasks):
    """Manually trigger the daily digest."""
    background_tasks.add_task(run_daily_digest)
    return TriggerResponse(
        message="Daily digest triggered",
        status="started",
    )


@app.get("/jobs")
async def get_scheduled_jobs():
    """Get list of scheduled jobs."""
    return {"jobs": scheduler.get_jobs()}


# --- Entry Point ---

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
