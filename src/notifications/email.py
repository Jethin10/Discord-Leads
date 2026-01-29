"""Email notification integration using Resend."""

from datetime import datetime
from typing import List, Optional

import resend
from loguru import logger

from src.config import get_settings


class EmailNotifier:
    """Send notifications via email using Resend API."""

    def __init__(self):
        settings = get_settings()
        resend.api_key = settings.resend_api_key
        self.recipient = settings.notification_email

    async def send_email(
        self,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None
    ) -> bool:
        """Send an email via Resend."""
        try:
            params = {
                "from": "DC-Intel <notifications@resend.dev>",
                "to": [self.recipient],
                "subject": subject,
                "html": html_content,
            }
            if text_content:
                params["text"] = text_content

            response = resend.Emails.send(params)
            logger.info(f"[Email] Sent successfully: {response.get('id', 'unknown')}")
            return True
        except Exception as e:
            logger.error(f"[Email] Failed to send: {e}")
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
        """Send a hot lead notification email."""
        
        pain_points_html = "".join(f"<li>{p}</li>" for p in pain_points)
        bots_html = "".join(f"<li>{b}</li>" for b in suggested_bots)
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; padding: 20px; }}
        .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, #ff6b35, #f7931e); color: white; padding: 25px; text-align: center; }}
        .header h1 {{ margin: 0; font-size: 24px; }}
        .content {{ padding: 25px; }}
        .stats {{ display: flex; justify-content: space-around; margin: 20px 0; padding: 15px; background: #f8f9fa; border-radius: 8px; }}
        .stat {{ text-align: center; }}
        .stat-value {{ font-size: 24px; font-weight: bold; color: #ff6b35; }}
        .stat-label {{ font-size: 12px; color: #666; text-transform: uppercase; }}
        .section {{ margin: 20px 0; }}
        .section h3 {{ color: #333; margin-bottom: 10px; }}
        .section ul {{ margin: 0; padding-left: 20px; color: #555; }}
        .outreach {{ background: #e8f4fd; padding: 15px; border-radius: 8px; border-left: 4px solid #2196f3; }}
        .btn {{ display: inline-block; background: #5865f2; color: white; padding: 12px 24px; border-radius: 8px; text-decoration: none; font-weight: 500; margin-top: 15px; }}
        .footer {{ padding: 15px; text-align: center; background: #f8f9fa; color: #888; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔥 HOT LEAD DETECTED!</h1>
        </div>
        <div class="content">
            <h2 style="margin-top: 0; color: #333;">{server_name}</h2>
            
            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{members:,}</div>
                    <div class="stat-label">Members</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{score:.1f}</div>
                    <div class="stat-label">Lead Score</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{source}</div>
                    <div class="stat-label">Source</div>
                </div>
            </div>
            
            <div class="section">
                <h3>🎯 Pain Points</h3>
                <ul>{pain_points_html}</ul>
            </div>
            
            <div class="section">
                <h3>💡 Bot Opportunities</h3>
                <ul>{bots_html}</ul>
            </div>
            
            <div class="section">
                <h3>📝 Outreach Angle</h3>
                <div class="outreach">{outreach_angle}</div>
            </div>
            
            <a href="{invite_link}" class="btn">Join Server →</a>
        </div>
        <div class="footer">
            Detected by DC-Intel at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
</body>
</html>
"""
        
        return await self.send_email(
            subject=f"🔥 HOT LEAD: {server_name} (Score: {score:.1f})",
            html_content=html
        )

    async def send_daily_digest(
        self,
        total_discovered: int,
        total_analyzed: int,
        hot_leads: List[dict],
        warm_leads: List[dict],
    ) -> bool:
        """Send daily digest email."""
        
        today = datetime.now().strftime("%B %d, %Y")
        
        # Generate leads table rows
        lead_rows = ""
        for i, lead in enumerate(hot_leads[:10], 1):
            lead_rows += f"""
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">{i}</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">
                    <strong>{lead['name']}</strong><br>
                    <span style="color: #666; font-size: 12px;">{lead.get('niche', 'Unknown')}</span>
                </td>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">{lead['members']:,}</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">
                    <span style="background: #ff6b35; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold;">
                        {lead['score']:.1f}
                    </span>
                </td>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">
                    <a href="{lead['invite_link']}" style="color: #5865f2;">Join</a>
                </td>
            </tr>
            """

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; padding: 20px; }}
        .container {{ max-width: 700px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, #5865f2, #3b4dde); color: white; padding: 25px; text-align: center; }}
        .content {{ padding: 25px; }}
        .stats {{ display: flex; justify-content: space-around; margin: 20px 0; }}
        .stat {{ text-align: center; padding: 15px; background: #f8f9fa; border-radius: 8px; flex: 1; margin: 0 5px; }}
        .stat-value {{ font-size: 28px; font-weight: bold; color: #5865f2; }}
        .stat-label {{ font-size: 12px; color: #666; text-transform: uppercase; margin-top: 5px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        th {{ background: #f8f9fa; padding: 12px; text-align: left; font-weight: 600; color: #333; }}
        .footer {{ padding: 15px; text-align: center; background: #f8f9fa; color: #888; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 DC-Intel Daily Digest</h1>
            <p style="margin: 10px 0 0 0; opacity: 0.9;">{today}</p>
        </div>
        <div class="content">
            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{total_discovered}</div>
                    <div class="stat-label">Discovered</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{total_analyzed}</div>
                    <div class="stat-label">Analyzed</div>
                </div>
                <div class="stat">
                    <div class="stat-value" style="color: #ff6b35;">{len(hot_leads)}</div>
                    <div class="stat-label">🔥 Hot Leads</div>
                </div>
                <div class="stat">
                    <div class="stat-value" style="color: #ffc107;">{len(warm_leads)}</div>
                    <div class="stat-label">🌡️ Warm Leads</div>
                </div>
            </div>
            
            <h2 style="color: #333; margin-top: 30px;">🔥 Top Hot Leads</h2>
            <table>
                <thead>
                    <tr>
                        <th>#</th>
                        <th>Server</th>
                        <th>Members</th>
                        <th>Score</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>
                    {lead_rows if lead_rows else '<tr><td colspan="5" style="text-align: center; padding: 20px; color: #888;">No hot leads today</td></tr>'}
                </tbody>
            </table>
            
            {"<h3 style='color: #666; margin-top: 30px;'>🌡️ Warm Leads: " + ", ".join(lead['name'] for lead in warm_leads[:10]) + "</h3>" if warm_leads else ""}
        </div>
        <div class="footer">
            Generated by DC-Intel | Check Google Docs for full reports
        </div>
    </div>
</body>
</html>
"""
        
        return await self.send_email(
            subject=f"📊 DC-Intel Daily: {len(hot_leads)} Hot Leads | {today}",
            html_content=html
        )
