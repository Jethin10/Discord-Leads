"""Google Docs integration for server reports."""

import base64
import json
from datetime import datetime
from typing import List, Optional, Dict, Any

from google.oauth2 import service_account
from googleapiclient.discovery import build
from loguru import logger

from src.config import get_settings


class GoogleDocsReporter:
    """Generate and manage reports in Google Docs."""

    SCOPES = [
        "https://www.googleapis.com/auth/documents",
        "https://www.googleapis.com/auth/drive",
    ]

    def __init__(self):
        settings = get_settings()
        self.folder_id = settings.google_docs_folder_id
        self.docs_service = None
        self.drive_service = None
        
        if settings.google_credentials:
            self._init_services(settings.google_credentials)

    def _init_services(self, credentials_dict: dict):
        """Initialize Google API services."""
        try:
            credentials = service_account.Credentials.from_service_account_info(
                credentials_dict,
                scopes=self.SCOPES
            )
            self.docs_service = build("docs", "v1", credentials=credentials)
            self.drive_service = build("drive", "v3", credentials=credentials)
            logger.info("[GoogleDocs] Services initialized successfully")
        except Exception as e:
            logger.error(f"[GoogleDocs] Failed to initialize: {e}")

    async def create_server_report(
        self,
        server_name: str,
        members: int,
        niche: str,
        source: str,
        invite_link: str,
        lead_score: float,
        lead_status: str,
        pain_points: List[str],
        suggested_bots: List[str],
        outreach_angle: str,
        score_breakdown: Dict[str, Any],
    ) -> Optional[str]:
        """
        Create a detailed server report in Google Docs.
        
        Returns the document URL if successful.
        """
        if not self.docs_service:
            logger.warning("[GoogleDocs] Service not initialized")
            return None

        try:
            # Create document
            doc_title = f"[{lead_status}] {server_name} - {datetime.now().strftime('%Y-%m-%d')}"
            document = self.docs_service.documents().create(body={"title": doc_title}).execute()
            doc_id = document.get("documentId")

            # Build content
            content = self._build_report_content(
                server_name=server_name,
                members=members,
                niche=niche,
                source=source,
                invite_link=invite_link,
                lead_score=lead_score,
                lead_status=lead_status,
                pain_points=pain_points,
                suggested_bots=suggested_bots,
                outreach_angle=outreach_angle,
                score_breakdown=score_breakdown,
            )

            # Update document with content
            self.docs_service.documents().batchUpdate(
                documentId=doc_id, body={"requests": content}
            ).execute()

            # Move to folder if specified
            if self.folder_id:
                self.drive_service.files().update(
                    fileId=doc_id,
                    addParents=self.folder_id,
                    fields="id, parents"
                ).execute()

            doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"
            logger.info(f"[GoogleDocs] Created report: {doc_url}")
            return doc_url

        except Exception as e:
            logger.error(f"[GoogleDocs] Failed to create report: {e}")
            return None

    def _build_report_content(
        self,
        server_name: str,
        members: int,
        niche: str,
        source: str,
        invite_link: str,
        lead_score: float,
        lead_status: str,
        pain_points: List[str],
        suggested_bots: List[str],
        outreach_angle: str,
        score_breakdown: Dict[str, Any],
    ) -> List[dict]:
        """Build the document content requests."""
        requests = []
        
        # Title
        requests.append({
            "insertText": {
                "location": {"index": 1},
                "text": f"📊 Lead Report: {server_name}\n\n"
            }
        })

        # Overview section
        overview = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 OVERVIEW
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Server Name: {server_name}
Members: {members:,}
Niche: {niche}
Source: {source}
Invite: {invite_link}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

"""
        requests.append({"insertText": {"location": {"index": 1}, "text": overview}})

        # Lead Score section
        score_text = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 LEAD SCORE: {lead_score:.1f}/100 [{lead_status}]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Score Breakdown:
"""
        for key, data in score_breakdown.items():
            if isinstance(data, dict):
                score_text += f"  • {key.replace('_', ' ').title()}: {data.get('score', 0):.1f} (weight: {data.get('weight', 0)*100:.0f}%)\n"
        
        requests.append({"insertText": {"location": {"index": 1}, "text": score_text}})

        # Pain Points section
        pain_text = f"""

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 PAIN POINTS IDENTIFIED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
        for i, pain in enumerate(pain_points, 1):
            pain_text += f"{i}. {pain}\n"

        requests.append({"insertText": {"location": {"index": 1}, "text": pain_text}})

        # Bot Opportunities section
        bot_text = f"""

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 BOT OPPORTUNITIES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
        for i, bot in enumerate(suggested_bots, 1):
            bot_text += f"{i}. {bot}\n"

        requests.append({"insertText": {"location": {"index": 1}, "text": bot_text}})

        # Outreach section
        outreach_text = f"""

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📝 RECOMMENDED OUTREACH ANGLE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{outreach_angle}


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚀 NEXT STEPS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Join server via invite link
2. Observe activity for 24-48 hours
3. Identify the owner/admin
4. Send personalized outreach using the angle above
5. Follow up after 3-5 days if no response

"""
        requests.append({"insertText": {"location": {"index": 1}, "text": outreach_text}})

        # Reverse the requests (Google Docs inserts at index)
        requests.reverse()
        
        return requests

    async def create_daily_summary(
        self,
        date: datetime,
        total_discovered: int,
        total_analyzed: int,
        hot_leads: List[dict],
        warm_leads: List[dict],
    ) -> Optional[str]:
        """Create a daily summary document."""
        if not self.docs_service:
            return None

        try:
            doc_title = f"DC-Intel Daily Summary - {date.strftime('%Y-%m-%d')}"
            document = self.docs_service.documents().create(body={"title": doc_title}).execute()
            doc_id = document.get("documentId")

            # Build summary content
            content = f"""📊 DC-Intel Daily Summary
{date.strftime('%B %d, %Y')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📈 STATISTICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Servers Discovered: {total_discovered}
Servers Analyzed: {total_analyzed}
Hot Leads (80+): {len(hot_leads)}
Warm Leads (60-79): {len(warm_leads)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔥 HOT LEADS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
            for i, lead in enumerate(hot_leads, 1):
                content += f"""
{i}. {lead['name']} (Score: {lead['score']:.1f})
   Members: {lead['members']:,}
   Invite: {lead['invite_link']}
"""

            if warm_leads:
                content += """

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🌡️ WARM LEADS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
                for i, lead in enumerate(warm_leads[:20], 1):
                    content += f"{i}. {lead['name']} (Score: {lead['score']:.1f})\n"

            # Insert content
            self.docs_service.documents().batchUpdate(
                documentId=doc_id,
                body={"requests": [{"insertText": {"location": {"index": 1}, "text": content}}]}
            ).execute()

            # Move to folder
            if self.folder_id:
                self.drive_service.files().update(
                    fileId=doc_id,
                    addParents=self.folder_id,
                    fields="id, parents"
                ).execute()

            return f"https://docs.google.com/document/d/{doc_id}/edit"

        except Exception as e:
            logger.error(f"[GoogleDocs] Failed to create summary: {e}")
            return None
