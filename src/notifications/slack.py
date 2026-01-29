"""Slack notification integration."""

import json
from datetime import datetime
from typing import List, Optional

import httpx
from loguru import logger

from src.config import get_settings


class SlackNotifier:
    """Send notifications via Slack webhook."""

    def __init__(self):
        settings = get_settings()
        self.webhook_url = settings.slack_webhook_url

    async def send_message(self, text: str, blocks: Optional[List[dict]] = None) -> bool:
        """Send a simple text message to Slack."""
        payload = {"text": text}
        if blocks:
            payload["blocks"] = blocks

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                if response.status_code == 200:
                    logger.info("[Slack] Message sent successfully")
                    return True
                else:
                    logger.error(f"[Slack] Failed to send: {response.status_code} - {response.text}")
                    return False
        except Exception as e:
            logger.error(f"[Slack] Error sending message: {e}")
            return False

    async def send_hot_lead_alert(
        self,
        server_name: str,
        members: int,
        score: float,
        pain_points: List[str],
        suggested_bots: List[str],
        outreach_angle: str,
        invite_link: str,
        source: str,
    ) -> bool:
        """Send a rich notification for a hot lead."""
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "🔥 HOT LEAD DETECTED!",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Server Name:*\n{server_name}"},
                    {"type": "mrkdwn", "text": f"*Members:*\n{members:,}"},
                    {"type": "mrkdwn", "text": f"*Lead Score:*\n{score:.1f}/100"},
                    {"type": "mrkdwn", "text": f"*Source:*\n{source}"},
                ]
            },
            {"type": "divider"},
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*🎯 Pain Points:*\n" + "\n".join(f"• {p}" for p in pain_points[:3])
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*💡 Bot Opportunities:*\n" + "\n".join(f"• {b}" for b in suggested_bots[:3])
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*📝 Outreach Angle:*\n_{outreach_angle}_"
                }
            },
            {"type": "divider"},
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Join Server", "emoji": True},
                        "url": invite_link,
                        "style": "primary"
                    }
                ]
            },
            {
                "type": "context",
                "elements": [
                    {"type": "mrkdwn", "text": f"Detected at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"}
                ]
            }
        ]

        return await self.send_message(
            text=f"🔥 HOT LEAD: {server_name} (Score: {score:.1f})",
            blocks=blocks
        )

    async def send_daily_digest(
        self,
        total_discovered: int,
        total_analyzed: int,
        hot_leads: List[dict],
        warm_leads: List[dict],
    ) -> bool:
        """Send daily digest summary."""
        
        today = datetime.now().strftime("%B %d, %Y")
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📊 DC-Intel Daily Digest - {today}",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Servers Discovered:*\n{total_discovered}"},
                    {"type": "mrkdwn", "text": f"*Servers Analyzed:*\n{total_analyzed}"},
                    {"type": "mrkdwn", "text": f"*🔥 Hot Leads:*\n{len(hot_leads)}"},
                    {"type": "mrkdwn", "text": f"*🌡️ Warm Leads:*\n{len(warm_leads)}"},
                ]
            },
            {"type": "divider"},
        ]

        # Add top hot leads
        if hot_leads:
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": "*🔥 Top Hot Leads:*"}
            })
            
            for i, lead in enumerate(hot_leads[:5], 1):
                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{i}. *{lead['name']}* ({lead['members']:,} members)\n   Score: {lead['score']:.1f} | <{lead['invite_link']}|Join>"
                    }
                })

        # Add warm leads summary
        if warm_leads:
            blocks.append({"type": "divider"})
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*🌡️ Warm Leads ({len(warm_leads)}):*\n" + 
                            ", ".join(lead['name'] for lead in warm_leads[:10])
                }
            })

        blocks.append({
            "type": "context",
            "elements": [
                {"type": "mrkdwn", "text": "Generated by DC-Intel | Check Google Docs for full reports"}
            ]
        })

        return await self.send_message(
            text=f"📊 Daily Digest: {len(hot_leads)} hot leads, {len(warm_leads)} warm leads",
            blocks=blocks
        )

    async def send_error_alert(self, error_type: str, error_message: str) -> bool:
        """Send error notification."""
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"⚠️ *DC-Intel Error*\n*Type:* {error_type}\n*Message:* {error_message}"
                }
            }
        ]
        return await self.send_message(text=f"⚠️ Error: {error_type}", blocks=blocks)
