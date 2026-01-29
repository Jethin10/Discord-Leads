"""Main pipeline orchestrator for DC-Intel."""

import asyncio
from datetime import datetime
from typing import List, Optional

from loguru import logger
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import get_settings
from src.database import (
    AsyncSessionLocal,
    DiscordServer,
    LeadStatus,
    AnalysisLog,
    init_db,
)
from src.discovery import DiscoveredServer
from src.discovery.disboard import DisboardScraper
from src.discovery.discord_me import DiscordMeScraper
from src.discovery.discord_servers import DiscordServersScraper
from src.discovery.reddit import RedditScraper
from src.discovery.youtube import YouTubeScraper
from src.analysis.gemini import GeminiAnalyzer
from src.analysis.scoring import IntelligentLeadScorer, LeadStatus as ScoringLeadStatus
from src.notifications.slack import SlackNotifier
from src.notifications.email import EmailNotifier
from src.storage.google_docs import GoogleDocsReporter


class DCIntelPipeline:
    """Main orchestrator for the DC-Intel discovery and analysis pipeline."""

    def __init__(self):
        settings = get_settings()
        self.settings = settings
        
        # Initialize components
        self.scrapers = []
        self.analyzer = GeminiAnalyzer()
        self.scorer = IntelligentLeadScorer()
        self.slack = SlackNotifier()
        self.email = EmailNotifier()
        self.docs = GoogleDocsReporter()

    async def initialize(self):
        """Initialize all components."""
        await init_db()
        
        settings = self.settings
        
        # Initialize scrapers
        self.scrapers = [
            DisboardScraper(
                min_members=settings.min_members,
                max_members=settings.max_members
            ),
            DiscordMeScraper(
                min_members=settings.min_members,
                max_members=settings.max_members
            ),
            DiscordServersScraper(
                min_members=settings.min_members,
                max_members=settings.max_members
            ),
        ]
        
        # Add Reddit if configured
        if settings.reddit_enabled:
            self.scrapers.append(RedditScraper(
                min_members=settings.min_members,
                max_members=settings.max_members,
                reddit_client_id=settings.reddit_client_id,
                reddit_client_secret=settings.reddit_client_secret,
                reddit_user_agent=settings.reddit_user_agent,
            ))
        
        # Add YouTube scraper
        self.scrapers.append(YouTubeScraper(
            min_members=settings.min_members,
            max_members=settings.max_members
        ))
        
        logger.info(f"Initialized {len(self.scrapers)} scrapers")

    async def run_discovery(self, keywords: Optional[List[str]] = None) -> List[DiscoveredServer]:
        """
        Run discovery across all sources.
        
        Returns list of all discovered servers.
        """
        all_discovered = []
        
        for scraper in self.scrapers:
            try:
                logger.info(f"Running {scraper.source_name} discovery...")
                discovered = await scraper.discover(keywords)
                all_discovered.extend(discovered)
                logger.info(f"{scraper.source_name}: Found {len(discovered)} servers")
            except Exception as e:
                logger.error(f"{scraper.source_name} discovery failed: {e}")
            finally:
                await scraper.close()

        logger.info(f"Total discovered: {len(all_discovered)} servers")
        return all_discovered

    async def validate_and_store(
        self,
        discovered: List[DiscoveredServer],
        session: AsyncSession
    ) -> List[DiscordServer]:
        """
        Validate invites and store new servers in database.
        
        Returns list of new server records.
        """
        new_servers = []
        
        for server in discovered:
            try:
                # Check if already exists
                existing = await session.execute(
                    select(DiscordServer).where(
                        DiscordServer.invite_link == server.invite_link
                    )
                )
                if existing.scalar_one_or_none():
                    continue
                
                # Create new record
                db_server = DiscordServer(
                    name=server.name,
                    members=server.members,
                    niche=server.niche,
                    source=server.source,
                    invite_link=server.invite_link,
                    raw_metadata=server.to_dict(),
                )
                session.add(db_server)
                new_servers.append(db_server)
                
            except Exception as e:
                logger.warning(f"Failed to store {server.name}: {e}")
                continue
        
        await session.commit()
        logger.info(f"Stored {len(new_servers)} new servers")
        return new_servers

    async def analyze_servers(
        self,
        servers: List[DiscordServer],
        session: AsyncSession
    ) -> List[DiscordServer]:
        """
        Run AI analysis on servers and update with scores.
        
        Returns list of analyzed servers.
        """
        analyzed = []
        
        for server in servers:
            try:
                logger.info(f"Analyzing: {server.name}")
                
                # Run AI analysis
                result = await self.analyzer.analyze_server(
                    name=server.name,
                    members=server.members,
                    niche=server.niche or "Unknown",
                    description=server.raw_metadata.get("description"),
                    tags=server.raw_metadata.get("tags"),
                    source=server.source,
                    activity=server.raw_metadata.get("bump_time"),
                )
                
                # Calculate lead score
                score = self.scorer.calculate_score(
                    members=server.members,
                    niche=server.niche,
                    tags=server.raw_metadata.get("tags"),
                    description=server.raw_metadata.get("description"),
                    bump_time=server.raw_metadata.get("bump_time"),
                    ai_automation_need=result.automation_need_score,
                    ai_payment_likelihood=result.payment_likelihood,
                    pain_points=result.pain_points,
                    admin_workload_indicators=result.admin_workload_indicators,
                    growth_signals=result.growth_signals,
                )
                
                # Update server record
                server.pain_points = result.pain_points
                server.suggested_bots = result.suggested_bots
                server.automation_need_score = result.automation_need_score
                server.payment_likelihood = result.payment_likelihood
                server.lead_score = score.total_score
                server.lead_status = score.status.value
                server.analysis_raw = {
                    "ai_result": result.to_dict(),
                    "score_breakdown": score.breakdown,
                    "outreach_angle": result.outreach_angle,
                }
                
                # Log analysis
                log = AnalysisLog(
                    server_id=server.id,
                    model_used="gemini-1.5-pro",
                    analysis_result=result.to_dict(),
                )
                session.add(log)
                
                analyzed.append(server)
                
            except Exception as e:
                logger.error(f"Failed to analyze {server.name}: {e}")
                continue
        
        await session.commit()
        logger.info(f"Analyzed {len(analyzed)} servers")
        return analyzed

    async def notify_hot_leads(
        self,
        servers: List[DiscordServer]
    ) -> int:
        """
        Send notifications for hot leads.
        
        Returns count of notifications sent.
        """
        hot_leads = [s for s in servers if s.lead_status == LeadStatus.HOT.value]
        notified = 0
        
        for server in hot_leads:
            try:
                analysis = server.analysis_raw or {}
                
                # Send Slack notification
                await self.slack.send_hot_lead_alert(
                    server_name=server.name,
                    members=server.members,
                    score=server.lead_score,
                    pain_points=server.pain_points or [],
                    suggested_bots=server.suggested_bots or [],
                    outreach_angle=analysis.get("outreach_angle", ""),
                    invite_link=server.invite_link,
                    source=server.source,
                )
                
                # Send email notification
                await self.email.send_hot_lead_alert(
                    server_name=server.name,
                    members=server.members,
                    score=server.lead_score,
                    pain_points=server.pain_points or [],
                    suggested_bots=server.suggested_bots or [],
                    outreach_angle=analysis.get("outreach_angle", ""),
                    invite_link=server.invite_link,
                    source=server.source,
                )
                
                # Create Google Docs report
                if self.settings.google_docs_enabled:
                    await self.docs.create_server_report(
                        server_name=server.name,
                        members=server.members,
                        niche=server.niche or "Unknown",
                        source=server.source,
                        invite_link=server.invite_link,
                        lead_score=server.lead_score,
                        lead_status=server.lead_status,
                        pain_points=server.pain_points or [],
                        suggested_bots=server.suggested_bots or [],
                        outreach_angle=analysis.get("outreach_angle", ""),
                        score_breakdown=analysis.get("score_breakdown", {}),
                    )
                
                notified += 1
                
            except Exception as e:
                logger.error(f"Failed to notify for {server.name}: {e}")
                continue
        
        logger.info(f"Sent notifications for {notified} hot leads")
        return notified

    async def send_daily_digest(self, session: AsyncSession):
        """Send daily digest with all leads."""
        # Get today's leads
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        
        hot_result = await session.execute(
            select(DiscordServer).where(
                DiscordServer.lead_status == LeadStatus.HOT.value,
                DiscordServer.discovered_at >= today_start
            ).order_by(DiscordServer.lead_score.desc())
        )
        hot_leads = hot_result.scalars().all()
        
        warm_result = await session.execute(
            select(DiscordServer).where(
                DiscordServer.lead_status == LeadStatus.WARM.value,
                DiscordServer.discovered_at >= today_start
            ).order_by(DiscordServer.lead_score.desc())
        )
        warm_leads = warm_result.scalars().all()
        
        # Get total counts
        total_discovered = await session.execute(
            select(func.count(DiscordServer.id)).where(
                DiscordServer.discovered_at >= today_start
            )
        )
        discovered_count = total_discovered.scalar() or 0
        
        total_analyzed = await session.execute(
            select(func.count(AnalysisLog.id)).where(
                AnalysisLog.analyzed_at >= today_start
            )
        )
        analyzed_count = total_analyzed.scalar() or 0
        
        # Format lead data
        hot_data = [
            {
                "name": s.name,
                "members": s.members,
                "score": s.lead_score,
                "invite_link": s.invite_link,
                "niche": s.niche,
            }
            for s in hot_leads
        ]
        warm_data = [
            {
                "name": s.name,
                "members": s.members,
                "score": s.lead_score,
                "invite_link": s.invite_link,
            }
            for s in warm_leads
        ]
        
        # Send notifications
        await self.slack.send_daily_digest(
            total_discovered=discovered_count,
            total_analyzed=analyzed_count,
            hot_leads=hot_data,
            warm_leads=warm_data,
        )
        
        await self.email.send_daily_digest(
            total_discovered=discovered_count,
            total_analyzed=analyzed_count,
            hot_leads=hot_data,
            warm_leads=warm_data,
        )
        
        # Create daily summary doc
        if self.settings.google_docs_enabled:
            await self.docs.create_daily_summary(
                date=datetime.utcnow(),
                total_discovered=discovered_count,
                total_analyzed=analyzed_count,
                hot_leads=hot_data,
                warm_leads=warm_data,
            )

    async def run_full_pipeline(self, keywords: Optional[List[str]] = None):
        """Run the complete discovery and analysis pipeline."""
        logger.info("=" * 50)
        logger.info("Starting DC-Intel Pipeline")
        logger.info("=" * 50)
        
        await self.initialize()
        
        async with AsyncSessionLocal() as session:
            # Step 1: Discovery
            discovered = await self.run_discovery(keywords)
            
            # Step 2: Validate and store
            new_servers = await self.validate_and_store(discovered, session)
            
            # Step 3: Analyze new servers
            analyzed = await self.analyze_servers(new_servers, session)
            
            # Step 4: Notify hot leads
            await self.notify_hot_leads(analyzed)
            
            logger.info("=" * 50)
            logger.info("Pipeline completed")
            logger.info(f"Discovered: {len(discovered)}")
            logger.info(f"New servers: {len(new_servers)}")
            logger.info(f"Analyzed: {len(analyzed)}")
            hot_count = sum(1 for s in analyzed if s.lead_status == LeadStatus.HOT.value)
            warm_count = sum(1 for s in analyzed if s.lead_status == LeadStatus.WARM.value)
            logger.info(f"Hot leads: {hot_count}")
            logger.info(f"Warm leads: {warm_count}")
            logger.info("=" * 50)


async def run_pipeline(keywords: Optional[List[str]] = None):
    """Convenience function to run the pipeline."""
    pipeline = DCIntelPipeline()
    await pipeline.run_full_pipeline(keywords)


async def run_daily_digest():
    """Convenience function to send daily digest."""
    pipeline = DCIntelPipeline()
    await pipeline.initialize()
    async with AsyncSessionLocal() as session:
        await pipeline.send_daily_digest(session)
