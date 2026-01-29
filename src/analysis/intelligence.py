"""Competitive intelligence and market awareness features."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import re

from loguru import logger


@dataclass
class CompetitorBot:
    """Known competitor bot information."""
    name: str
    features: List[str]
    typical_price: str
    weaknesses: List[str]


# Known competitor bots and their weaknesses
COMPETITOR_BOTS = {
    "mee6": CompetitorBot(
        name="MEE6",
        features=["leveling", "moderation", "welcome"],
        typical_price="$12/month premium",
        weaknesses=["Generic features", "Expensive for full feature set", "No customization", "Slow support"]
    ),
    "carl-bot": CompetitorBot(
        name="Carl-bot",
        features=["reaction roles", "automod", "logging"],
        typical_price="$5/month",
        weaknesses=["Complex setup", "Limited custom features", "Template-based"]
    ),
    "dyno": CompetitorBot(
        name="Dyno",
        features=["moderation", "automod", "custom commands"],
        typical_price="$5/month",
        weaknesses=["Outdated UI", "Limited integrations", "No custom logic"]
    ),
    "statbot": CompetitorBot(
        name="Statbot",
        features=["statistics", "leaderboards", "activity tracking"],
        typical_price="$5/month",
        weaknesses=["Only analytics", "No automation", "Limited customization"]
    ),
}


@dataclass
class ServerInsight:
    """Deep insights about a server's needs."""
    
    # Detected existing bots
    likely_bots_used: List[str]
    bot_gaps: List[str]  # What they're missing
    
    # Opportunity analysis
    quick_win_features: List[str]  # Easy to build, high impact
    complex_features: List[str]  # Longer projects
    
    # Competitive positioning
    competitor_weaknesses: List[str]  # How to position against existing bots
    unique_value_prop: str  # What makes custom better for them
    
    # Timing signals
    urgency_indicators: List[str]
    best_outreach_time: str
    
    # Risk factors
    red_flags: List[str]
    objection_handling: Dict[str, str]


class MarketIntelligence:
    """
    Provides competitive intelligence and market awareness
    to make DC-Intel smarter about opportunities.
    """

    # Signals that indicate existing bot usage
    BOT_DETECTION_PATTERNS = {
        "mee6": ["!rank", "!levels", "mee6"],
        "carl-bot": ["carl-bot", "reaction roles", "carlbot"],
        "dyno": ["dyno", "?help", "?ban"],
        "statbot": ["statbot", "server stats"],
        "tickettool": ["ticket", "support ticket"],
    }

    # Red flags that might indicate low-quality leads
    RED_FLAGS = [
        "inactive", "dead server", "selling server",
        "looking for free", "no budget", "volunteer",
        "just starting", "brand new", "test server",
    ]

    # Urgency signals
    URGENCY_SIGNALS = [
        "asap", "urgent", "need help", "overwhelmed",
        "tournament tomorrow", "event coming up",
        "can't keep up", "too much work", "hiring",
    ]

    def analyze_server(
        self,
        name: str,
        description: Optional[str],
        tags: Optional[List[str]],
        pain_points: Optional[List[str]],
        suggested_bots: Optional[List[str]],
        members: int,
    ) -> ServerInsight:
        """Generate deep insights about a server."""
        
        text = f"{name} {description or ''} {' '.join(tags or [])} {' '.join(pain_points or '')}".lower()
        
        # Detect existing bots
        likely_bots = self._detect_existing_bots(text)
        
        # Identify gaps
        bot_gaps = self._identify_gaps(likely_bots, pain_points or [])
        
        # Categorize features
        quick_wins, complex_features = self._categorize_features(suggested_bots or [], pain_points or [])
        
        # Competitive positioning
        competitor_weaknesses = self._get_competitor_weaknesses(likely_bots)
        unique_value = self._generate_unique_value_prop(pain_points, members)
        
        # Timing
        urgency = self._detect_urgency(text)
        outreach_time = self._suggest_outreach_time(urgency)
        
        # Risks
        red_flags = self._detect_red_flags(text, members)
        objections = self._prepare_objection_handling(pain_points, members)
        
        return ServerInsight(
            likely_bots_used=likely_bots,
            bot_gaps=bot_gaps,
            quick_win_features=quick_wins,
            complex_features=complex_features,
            competitor_weaknesses=competitor_weaknesses,
            unique_value_prop=unique_value,
            urgency_indicators=urgency,
            best_outreach_time=outreach_time,
            red_flags=red_flags,
            objection_handling=objections,
        )

    def _detect_existing_bots(self, text: str) -> List[str]:
        """Detect which bots the server likely uses."""
        detected = []
        for bot_name, patterns in self.BOT_DETECTION_PATTERNS.items():
            if any(pattern in text for pattern in patterns):
                detected.append(bot_name)
        return detected

    def _identify_gaps(self, existing_bots: List[str], pain_points: List[str]) -> List[str]:
        """Identify what features they're missing."""
        gaps = []
        
        # If they use generic bots, they need customization
        if "mee6" in existing_bots or "carl-bot" in existing_bots:
            gaps.append("Custom automation workflows")
            gaps.append("Server-specific features")
        
        # Analyze pain points for gaps
        pain_text = " ".join(pain_points).lower()
        
        if "manual" in pain_text:
            gaps.append("Automation for manual tasks")
        if "leaderboard" in pain_text or "ranking" in pain_text:
            gaps.append("Custom ranking/leaderboard system")
        if "tournament" in pain_text or "bracket" in pain_text:
            gaps.append("Tournament management")
        if "queue" in pain_text or "matchmaking" in pain_text:
            gaps.append("Queue/matchmaking system")
        if "verification" in pain_text or "wallet" in pain_text:
            gaps.append("Custom verification system")
        if "ticket" in pain_text or "support" in pain_text:
            gaps.append("Advanced ticket system")
        
        return gaps[:5]  # Top 5 gaps

    def _categorize_features(
        self,
        suggested_bots: List[str],
        pain_points: List[str]
    ) -> tuple[List[str], List[str]]:
        """Categorize features by complexity."""
        
        # Quick wins (1-2 weeks)
        quick_patterns = ["role", "welcome", "automod", "logging", "embed", "reaction", "poll"]
        # Complex (1+ month)
        complex_patterns = ["matchmaking", "tournament", "elo", "economy", "integration", "dashboard", "api"]
        
        quick_wins = []
        complex_features = []
        
        all_features = suggested_bots + pain_points
        
        for feature in all_features:
            feature_lower = feature.lower()
            if any(p in feature_lower for p in quick_patterns):
                quick_wins.append(feature)
            elif any(p in feature_lower for p in complex_patterns):
                complex_features.append(feature)
        
        return quick_wins[:3], complex_features[:3]

    def _get_competitor_weaknesses(self, existing_bots: List[str]) -> List[str]:
        """Get weaknesses of competitor bots they use."""
        weaknesses = []
        for bot in existing_bots:
            if bot in COMPETITOR_BOTS:
                weaknesses.extend(COMPETITOR_BOTS[bot].weaknesses[:2])
        
        if not weaknesses:
            weaknesses = ["Generic bots can't handle custom workflows", "Off-the-shelf solutions lack flexibility"]
        
        return weaknesses[:4]

    def _generate_unique_value_prop(self, pain_points: Optional[List[str]], members: int) -> str:
        """Generate unique value proposition for this server."""
        
        if not pain_points:
            return "Custom-built solution designed specifically for your server's unique needs."
        
        main_pain = pain_points[0] if pain_points else "workflow issues"
        
        if members >= 5000:
            return f"Enterprise-grade {main_pain.lower()} solution built to scale with your {members:,} member community."
        else:
            return f"Purpose-built bot that solves your {main_pain.lower()} - no subscription fees, you own the code."

    def _detect_urgency(self, text: str) -> List[str]:
        """Detect urgency signals."""
        detected = []
        for signal in self.URGENCY_SIGNALS:
            if signal in text:
                detected.append(signal)
        return detected

    def _suggest_outreach_time(self, urgency_indicators: List[str]) -> str:
        """Suggest best time to reach out."""
        if urgency_indicators:
            return "Immediate - they have urgent needs. Reach out within 24 hours."
        else:
            return "Standard - join server, observe 2-3 days, then reach out with specific observation."

    def _detect_red_flags(self, text: str, members: int) -> List[str]:
        """Detect potential red flags."""
        flags = []
        
        for flag in self.RED_FLAGS:
            if flag in text:
                flags.append(flag)
        
        if members < 200:
            flags.append("Very small server - may not have budget")
        
        return flags

    def _prepare_objection_handling(
        self,
        pain_points: Optional[List[str]],
        members: int
    ) -> Dict[str, str]:
        """Prepare responses to common objections."""
        objections = {
            "Too expensive": f"The bot saves you hours of manual work weekly. At {members:,} members, that's significant admin time recovered.",
            "We use existing bots": "Generic bots can't solve your specific {pain}. A custom solution eliminates workarounds.",
            "Not sure we need it": "I noticed [specific pain point]. How much time do you spend on that weekly?",
            "Need to think about it": "Happy to do a quick demo or proof of concept so you can see the value firsthand.",
        }
        
        if pain_points:
            objections["We use existing bots"] = objections["We use existing bots"].replace("{pain}", pain_points[0])
        
        return objections


# Singleton instance
market_intel = MarketIntelligence()
