"""Google Gemini AI integration for Discord server analysis."""

import json
from dataclasses import dataclass
from typing import List, Optional

import google.generativeai as genai
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import get_settings


@dataclass
class AnalysisResult:
    """Result of AI analysis for a Discord server."""
    
    pain_points: List[str]
    suggested_bots: List[str]
    automation_need_score: float
    payment_likelihood: float
    admin_workload_indicators: List[str]
    growth_signals: List[str]
    outreach_angle: str
    raw_response: dict

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "pain_points": self.pain_points,
            "suggested_bots": self.suggested_bots,
            "automation_need_score": self.automation_need_score,
            "payment_likelihood": self.payment_likelihood,
            "admin_workload_indicators": self.admin_workload_indicators,
            "growth_signals": self.growth_signals,
            "outreach_angle": self.outreach_angle,
        }


class GeminiAnalyzer:
    """Analyzes Discord servers using Google Gemini AI."""

    ANALYSIS_PROMPT = """You are an expert Discord community analyst helping a bot developer identify sales opportunities.

Analyze the following Discord server information and provide insights:

**Server Information:**
- Name: {name}
- Members: {members}
- Niche/Category: {niche}
- Description: {description}
- Tags: {tags}
- Source: {source}
- Activity Indicator: {activity}

**Your Task:**
Analyze this server and predict:

1. **Pain Points** (3-5 items): What manual tasks are they likely struggling with? What processes could be automated?

2. **Suggested Bot Solutions** (2-4 items): What specific bot features would solve their problems?

3. **Automation Need Score** (0.0-1.0): How desperately do they need automation?

4. **Payment Likelihood** (0.0-1.0): How likely are they to pay for a custom bot?
   - Consider: Member count, niche monetization potential, apparent professionalism

5. **Admin Workload Indicators**: What signs suggest mods/admins are overworked?

6. **Growth Signals**: What indicates this server is growing or active?

7. **Outreach Angle**: One sentence pitch for cold outreach to this server's owner.

**IMPORTANT**: Respond ONLY with valid JSON in this exact format:
{{
    "pain_points": ["pain point 1", "pain point 2", "pain point 3"],
    "suggested_bots": ["bot idea 1", "bot idea 2"],
    "automation_need_score": 0.75,
    "payment_likelihood": 0.65,
    "admin_workload_indicators": ["indicator 1", "indicator 2"],
    "growth_signals": ["signal 1", "signal 2"],
    "outreach_angle": "Your one-sentence pitch here"
}}

Do not include any text before or after the JSON."""

    def __init__(self):
        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)
        self.model = genai.GenerativeModel("gemini-1.5-pro")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def analyze_server(
        self,
        name: str,
        members: int,
        niche: str,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        source: str = "Unknown",
        activity: Optional[str] = None,
    ) -> AnalysisResult:
        """
        Analyze a Discord server and generate insights.
        
        Args:
            name: Server name
            members: Member count
            niche: Server category/niche
            description: Server description
            tags: Server tags
            source: Discovery source
            activity: Activity indicator (e.g., "bumped 1 hour ago")
            
        Returns:
            AnalysisResult with AI-generated insights
        """
        # Build prompt
        prompt = self.ANALYSIS_PROMPT.format(
            name=name,
            members=members,
            niche=niche or "Unknown",
            description=description or "Not available",
            tags=", ".join(tags) if tags else "None",
            source=source,
            activity=activity or "Unknown",
        )

        try:
            # Generate response
            response = await self.model.generate_content_async(
                prompt,
                generation_config=genai.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=1024,
                ),
            )

            # Parse JSON response
            response_text = response.text.strip()
            
            # Clean up response if needed
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            data = json.loads(response_text.strip())

            return AnalysisResult(
                pain_points=data.get("pain_points", []),
                suggested_bots=data.get("suggested_bots", []),
                automation_need_score=float(data.get("automation_need_score", 0.5)),
                payment_likelihood=float(data.get("payment_likelihood", 0.5)),
                admin_workload_indicators=data.get("admin_workload_indicators", []),
                growth_signals=data.get("growth_signals", []),
                outreach_angle=data.get("outreach_angle", ""),
                raw_response=data,
            )

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {e}")
            logger.debug(f"Raw response: {response.text[:500]}")
            # Return default analysis
            return self._get_default_analysis()
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise

    def _get_default_analysis(self) -> AnalysisResult:
        """Return a default analysis when AI fails."""
        return AnalysisResult(
            pain_points=["Unable to analyze - manual review recommended"],
            suggested_bots=["General utility bot"],
            automation_need_score=0.5,
            payment_likelihood=0.5,
            admin_workload_indicators=["Unknown"],
            growth_signals=["Unknown"],
            outreach_angle="I noticed your server and think I could help with automation.",
            raw_response={"error": "Analysis failed"},
        )

    async def batch_analyze(self, servers: List[dict]) -> List[AnalysisResult]:
        """
        Analyze multiple servers in sequence.
        
        Args:
            servers: List of server dictionaries with required fields
            
        Returns:
            List of AnalysisResult objects
        """
        results = []
        
        for i, server in enumerate(servers):
            logger.info(f"Analyzing server {i+1}/{len(servers)}: {server.get('name', 'Unknown')}")
            
            try:
                result = await self.analyze_server(
                    name=server.get("name", "Unknown"),
                    members=server.get("members", 0),
                    niche=server.get("niche", "Unknown"),
                    description=server.get("description"),
                    tags=server.get("tags"),
                    source=server.get("source", "Unknown"),
                    activity=server.get("bump_time") or server.get("activity"),
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to analyze {server.get('name')}: {e}")
                results.append(self._get_default_analysis())

        return results


# Convenience function
async def analyze_server(server_data: dict) -> AnalysisResult:
    """Quick function to analyze a single server."""
    analyzer = GeminiAnalyzer()
    return await analyzer.analyze_server(**server_data)
