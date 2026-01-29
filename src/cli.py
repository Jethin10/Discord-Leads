"""CLI interface for DC-Intel - easy commands for users."""

import asyncio
import sys
from datetime import datetime

import click
from loguru import logger

# Configure logging
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>",
    level="INFO",
)
logger.add(
    "logs/dc_intel_{time:YYYY-MM-DD}.log",
    rotation="1 day",
    retention="7 days",
    level="DEBUG",
)


@click.group()
@click.version_option(version="1.0.0", prog_name="DC-Intel")
def cli():
    """DC-Intel: Discord Client Intelligence System
    
    Automated lead generation for Discord bot developers.
    """
    pass


@cli.command()
@click.option("--keywords", "-k", multiple=True, help="Custom keywords to search")
@click.option("--source", "-s", type=click.Choice(["all", "disboard", "reddit", "youtube"]), default="all")
def discover(keywords, source):
    """Run the discovery pipeline to find new servers."""
    click.echo(click.style("\n🔍 Starting DC-Intel Discovery...\n", fg="cyan", bold=True))
    
    from src.workers.pipeline import run_pipeline
    
    kw_list = list(keywords) if keywords else None
    asyncio.run(run_pipeline(kw_list))
    
    click.echo(click.style("\n✅ Discovery complete!\n", fg="green", bold=True))


@cli.command()
def digest():
    """Send the daily digest report."""
    click.echo(click.style("\n📊 Sending daily digest...\n", fg="cyan"))
    
    from src.workers.pipeline import run_daily_digest
    asyncio.run(run_daily_digest())
    
    click.echo(click.style("✅ Digest sent!\n", fg="green"))


@cli.command()
@click.option("--status", "-s", type=click.Choice(["HOT", "WARM", "COLD", "all"]), default="all")
@click.option("--limit", "-l", default=10, help="Number of leads to show")
def leads(status, limit):
    """View discovered leads."""
    import asyncio
    from sqlalchemy import select, desc
    from src.database import AsyncSessionLocal, DiscordServer
    
    async def get_leads():
        async with AsyncSessionLocal() as session:
            query = select(DiscordServer).order_by(desc(DiscordServer.lead_score)).limit(limit)
            if status != "all":
                query = query.where(DiscordServer.lead_status == status)
            result = await session.execute(query)
            return result.scalars().all()
    
    servers = asyncio.run(get_leads())
    
    if not servers:
        click.echo(click.style("No leads found.", fg="yellow"))
        return
    
    click.echo(click.style(f"\n📋 Top {len(servers)} Leads:\n", fg="cyan", bold=True))
    
    for i, server in enumerate(servers, 1):
        status_emoji = {"HOT": "🔥", "WARM": "🌡️", "COLD": "❄️"}.get(server.lead_status, "⏸️")
        click.echo(f"{i}. {status_emoji} {server.name}")
        click.echo(f"   Members: {server.members:,} | Score: {server.lead_score:.1f} | {server.source}")
        click.echo(f"   {server.invite_link}\n")


@cli.command()
def stats():
    """Show current statistics."""
    import asyncio
    from sqlalchemy import select, func
    from src.database import AsyncSessionLocal, DiscordServer
    
    async def get_stats():
        async with AsyncSessionLocal() as session:
            total = await session.execute(select(func.count(DiscordServer.id)))
            hot = await session.execute(
                select(func.count(DiscordServer.id)).where(DiscordServer.lead_status == "HOT")
            )
            warm = await session.execute(
                select(func.count(DiscordServer.id)).where(DiscordServer.lead_status == "WARM")
            )
            return total.scalar(), hot.scalar(), warm.scalar()
    
    total, hot, warm = asyncio.run(get_stats())
    
    click.echo(click.style("\n📊 DC-Intel Statistics\n", fg="cyan", bold=True))
    click.echo(f"Total Servers: {total}")
    click.echo(f"🔥 Hot Leads:  {hot}")
    click.echo(f"🌡️  Warm Leads: {warm}")
    click.echo()


@cli.command()
def serve():
    """Start the API server."""
    click.echo(click.style("\n🚀 Starting DC-Intel API Server...\n", fg="cyan", bold=True))
    
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)


@cli.command()
def check():
    """Check configuration and credentials."""
    click.echo(click.style("\n🔧 Checking DC-Intel Configuration...\n", fg="cyan"))
    
    from src.config import get_settings
    
    try:
        settings = get_settings()
        
        checks = [
            ("Gemini API Key", bool(settings.gemini_api_key and "your_" not in settings.gemini_api_key)),
            ("Slack Webhook", bool(settings.slack_webhook_url and "xxx" not in settings.slack_webhook_url)),
            ("Resend API Key", bool(settings.resend_api_key and "xxx" not in settings.resend_api_key)),
            ("Notification Email", bool(settings.notification_email and "@" in settings.notification_email)),
            ("Reddit API", settings.reddit_enabled),
            ("Google Docs", settings.google_docs_enabled),
        ]
        
        all_ok = True
        for name, status in checks:
            if status:
                click.echo(click.style(f"  ✅ {name}", fg="green"))
            else:
                click.echo(click.style(f"  ❌ {name} - Not configured", fg="red"))
                if name in ["Gemini API Key", "Slack Webhook", "Resend API Key", "Notification Email"]:
                    all_ok = False
        
        click.echo()
        if all_ok:
            click.echo(click.style("✅ All required credentials configured!", fg="green", bold=True))
        else:
            click.echo(click.style("⚠️  Some required credentials missing. See docs/SETUP_CREDENTIALS.md", fg="yellow"))
        click.echo()
        
    except Exception as e:
        click.echo(click.style(f"❌ Error loading config: {e}", fg="red"))


@cli.command()
def init_db():
    """Initialize the database."""
    import asyncio
    from src.database import init_db
    
    click.echo("Initializing database...")
    asyncio.run(init_db())
    click.echo(click.style("✅ Database initialized!", fg="green"))


if __name__ == "__main__":
    cli()
