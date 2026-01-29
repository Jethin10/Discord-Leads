"""Enhanced lead scoring with intelligent context-aware analysis."""

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any

from loguru import logger

from src.config import get_settings


class LeadStatus(str, Enum):
    """Lead classification status."""
    HOT = "HOT"
    WARM = "WARM"
    COLD = "COLD"
    IGNORE = "IGNORE"


class NicheCategory(str, Enum):
    """Server niche categories with different scoring profiles."""
    ESPORTS = "esports"
    GAMING_COMMUNITY = "gaming_community"
    CRYPTO_NFT = "crypto_nft"
    CONTENT_CREATOR = "content_creator"
    EDUCATION = "education"
    BUSINESS = "business"
    MUSIC_ART = "music_art"
    SOCIAL = "social"
    ROLEPLAY = "roleplay"
    OTHER = "other"


@dataclass
class NicheProfile:
    """Scoring profile for different niches."""
    category: NicheCategory
    base_payment_multiplier: float
    automation_keywords: List[str]
    high_value_signals: List[str]
    typical_bot_needs: List[str]


# Niche-specific intelligence
NICHE_PROFILES: Dict[NicheCategory, NicheProfile] = {
    NicheCategory.ESPORTS: NicheProfile(
        category=NicheCategory.ESPORTS,
        base_payment_multiplier=1.4,
        automation_keywords=["tournament", "scrim", "ranked", "ladder", "matchmaking", "elo", "leaderboard", "bracket", "qualifier"],
        high_value_signals=["prize pool", "sponsor", "professional", "official"],
        typical_bot_needs=["Tournament bracket generator", "ELO/MMR tracker", "Match result logging", "Team registration", "Scrim finder"],
    ),
    NicheCategory.CRYPTO_NFT: NicheProfile(
        category=NicheCategory.CRYPTO_NFT,
        base_payment_multiplier=1.5,
        automation_keywords=["trading", "signals", "alpha", "mint", "whitelist", "holder", "verify", "wallet"],
        high_value_signals=["paid group", "premium", "vip", "exclusive"],
        typical_bot_needs=["Wallet verification", "Holder roles", "Price alerts", "Whitelist management", "Alpha distribution"],
    ),
    NicheCategory.CONTENT_CREATOR: NicheProfile(
        category=NicheCategory.CONTENT_CREATOR,
        base_payment_multiplier=1.3,
        automation_keywords=["subscriber", "member", "notification", "upload", "stream", "collab"],
        high_value_signals=["verified", "partner", "100k", "1m"],
        typical_bot_needs=["YouTube/Twitch integration", "Subscriber role sync", "Stream alerts", "Exclusive content access"],
    ),
    NicheCategory.GAMING_COMMUNITY: NicheProfile(
        category=NicheCategory.GAMING_COMMUNITY,
        base_payment_multiplier=1.0,
        automation_keywords=["lfg", "looking for group", "party", "clan", "guild", "recruitment"],
        high_value_signals=["active", "events", "giveaway"],
        typical_bot_needs=["LFG system", "Party finder", "Event scheduler", "Role management"],
    ),
    NicheCategory.EDUCATION: NicheProfile(
        category=NicheCategory.EDUCATION,
        base_payment_multiplier=1.2,
        automation_keywords=["course", "lesson", "tutor", "study", "homework", "exam", "class"],
        high_value_signals=["paid course", "mentor", "certificate"],
        typical_bot_needs=["Course access control", "Progress tracking", "Quiz bot", "Scheduling"],
    ),
    NicheCategory.BUSINESS: NicheProfile(
        category=NicheCategory.BUSINESS,
        base_payment_multiplier=1.5,
        automation_keywords=["client", "project", "ticket", "support", "sales", "lead"],
        high_value_signals=["agency", "company", "enterprise"],
        typical_bot_needs=["Ticket system", "CRM integration", "Invoice bot", "Client onboarding"],
    ),
}


@dataclass
class LeadScore:
    """Complete lead score with intelligent breakdown."""
    
    # Component scores (0-100)
    automation_need: float
    server_activity: float
    growth_trajectory: float
    admin_signals: float
    payment_likelihood: float
    niche_fit: float  # NEW: How well the niche fits our target
    
    # Final weighted score
    total_score: float
    status: LeadStatus
    
    # Intelligence
    detected_niche: NicheCategory
    confidence: float  # How confident we are in this score
    priority_rank: int = 0  # Rank among all leads (set later)
    
    # Reasoning
    score_explanation: str
    recommended_approach: str
    estimated_deal_size: str
    
    breakdown: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "automation_need": self.automation_need,
            "server_activity": self.server_activity,
            "growth_trajectory": self.growth_trajectory,
            "admin_signals": self.admin_signals,
            "payment_likelihood": self.payment_likelihood,
            "niche_fit": self.niche_fit,
            "total_score": self.total_score,
            "status": self.status.value,
            "detected_niche": self.detected_niche.value,
            "confidence": self.confidence,
            "priority_rank": self.priority_rank,
            "score_explanation": self.score_explanation,
            "recommended_approach": self.recommended_approach,
            "estimated_deal_size": self.estimated_deal_size,
            "breakdown": self.breakdown,
        }


class IntelligentLeadScorer:
    """
    Enhanced lead scorer with:
    - Niche-aware scoring
    - Confidence levels
    - Deal size estimation
    - Intelligent prioritization
    - Contextual recommendations
    """

    WEIGHTS = {
        "automation_need": 0.25,
        "server_activity": 0.15,
        "growth_trajectory": 0.10,
        "admin_signals": 0.15,
        "payment_likelihood": 0.25,
        "niche_fit": 0.10,
    }

    def __init__(self):
        settings = get_settings()
        self.hot_threshold = settings.hot_lead_threshold
        self.warm_threshold = settings.warm_lead_threshold

    def calculate_score(
        self,
        # Basic info
        members: int = 0,
        niche: Optional[str] = None,
        tags: Optional[List[str]] = None,
        description: Optional[str] = None,
        bump_time: Optional[str] = None,
        # AI analysis
        ai_automation_need: float = 0.5,
        ai_payment_likelihood: float = 0.5,
        pain_points: Optional[List[str]] = None,
        admin_workload_indicators: Optional[List[str]] = None,
        growth_signals: Optional[List[str]] = None,
        suggested_bots: Optional[List[str]] = None,
        outreach_angle: Optional[str] = None,
    ) -> LeadScore:
        """Calculate intelligent lead score with context awareness."""
        
        breakdown = {}
        confidence_factors = []
        
        # Detect niche category
        detected_niche, niche_confidence = self._detect_niche_category(
            niche, tags, description, pain_points
        )
        confidence_factors.append(niche_confidence)
        niche_profile = NICHE_PROFILES.get(detected_niche)
        
        # 1. Automation Need (25%)
        automation_score = self._score_automation_need(
            niche=niche,
            tags=tags,
            description=description,
            ai_score=ai_automation_need,
            pain_points=pain_points,
            niche_profile=niche_profile,
        )
        breakdown["automation_need"] = {
            "score": automation_score,
            "weight": self.WEIGHTS["automation_need"],
            "weighted": automation_score * self.WEIGHTS["automation_need"],
        }

        # 2. Server Activity (15%)
        activity_score, activity_confidence = self._score_activity(
            members=members,
            bump_time=bump_time,
        )
        confidence_factors.append(activity_confidence)
        breakdown["server_activity"] = {
            "score": activity_score,
            "weight": self.WEIGHTS["server_activity"],
            "weighted": activity_score * self.WEIGHTS["server_activity"],
        }

        # 3. Growth Trajectory (10%)
        growth_score = self._score_growth(
            members=members,
            growth_signals=growth_signals,
        )
        breakdown["growth_trajectory"] = {
            "score": growth_score,
            "weight": self.WEIGHTS["growth_trajectory"],
            "weighted": growth_score * self.WEIGHTS["growth_trajectory"],
        }

        # 4. Admin Signals (15%)
        admin_score = self._score_admin_signals(
            admin_workload_indicators=admin_workload_indicators,
            pain_points=pain_points,
        )
        breakdown["admin_signals"] = {
            "score": admin_score,
            "weight": self.WEIGHTS["admin_signals"],
            "weighted": admin_score * self.WEIGHTS["admin_signals"],
        }

        # 5. Payment Likelihood (25%)
        payment_score = self._score_payment_likelihood(
            niche=niche,
            tags=tags,
            description=description,
            members=members,
            ai_score=ai_payment_likelihood,
            niche_profile=niche_profile,
        )
        breakdown["payment_likelihood"] = {
            "score": payment_score,
            "weight": self.WEIGHTS["payment_likelihood"],
            "weighted": payment_score * self.WEIGHTS["payment_likelihood"],
        }

        # 6. Niche Fit (10%)
        niche_fit_score = self._score_niche_fit(detected_niche, niche_profile)
        breakdown["niche_fit"] = {
            "score": niche_fit_score,
            "weight": self.WEIGHTS["niche_fit"],
            "weighted": niche_fit_score * self.WEIGHTS["niche_fit"],
        }

        # Calculate total
        total_score = sum(item["weighted"] for item in breakdown.values())
        
        # Apply niche multiplier for high-value niches
        if niche_profile and total_score >= 60:
            total_score = min(100, total_score * niche_profile.base_payment_multiplier)
        
        total_score = round(total_score, 2)

        # Classify with more granularity
        if total_score >= self.hot_threshold:
            status = LeadStatus.HOT
        elif total_score >= self.warm_threshold:
            status = LeadStatus.WARM
        elif total_score >= 40:
            status = LeadStatus.COLD
        else:
            status = LeadStatus.IGNORE

        # Calculate confidence
        confidence = sum(confidence_factors) / len(confidence_factors) if confidence_factors else 0.5

        # Generate intelligence
        explanation = self._generate_explanation(
            total_score, status, detected_niche, breakdown, pain_points
        )
        approach = self._generate_approach(
            status, detected_niche, pain_points, suggested_bots, outreach_angle
        )
        deal_size = self._estimate_deal_size(members, detected_niche, total_score)

        return LeadScore(
            automation_need=automation_score,
            server_activity=activity_score,
            growth_trajectory=growth_score,
            admin_signals=admin_score,
            payment_likelihood=payment_score,
            niche_fit=niche_fit_score,
            total_score=total_score,
            status=status,
            detected_niche=detected_niche,
            confidence=round(confidence, 2),
            score_explanation=explanation,
            recommended_approach=approach,
            estimated_deal_size=deal_size,
            breakdown=breakdown,
        )

    def _detect_niche_category(
        self,
        niche: Optional[str],
        tags: Optional[List[str]],
        description: Optional[str],
        pain_points: Optional[List[str]],
    ) -> tuple[NicheCategory, float]:
        """Intelligently detect niche category with confidence."""
        text = f"{niche or ''} {' '.join(tags or [])} {description or ''} {' '.join(pain_points or '')}".lower()
        
        scores = {}
        for category, profile in NICHE_PROFILES.items():
            keyword_matches = sum(1 for kw in profile.automation_keywords if kw in text)
            signal_matches = sum(1 for sig in profile.high_value_signals if sig in text)
            scores[category] = keyword_matches * 2 + signal_matches * 3
        
        if not scores or max(scores.values()) == 0:
            return NicheCategory.OTHER, 0.3
        
        best_category = max(scores, key=scores.get)
        confidence = min(0.95, 0.4 + (scores[best_category] * 0.1))
        
        return best_category, confidence

    def _score_automation_need(
        self,
        niche: Optional[str],
        tags: Optional[List[str]],
        description: Optional[str],
        ai_score: float,
        pain_points: Optional[List[str]],
        niche_profile: Optional[NicheProfile],
    ) -> float:
        score = 40
        
        text = f"{niche or ''} {' '.join(tags or [])} {description or ''}".lower()
        
        # Niche-specific keywords
        if niche_profile:
            matches = sum(1 for kw in niche_profile.automation_keywords if kw in text)
            score += min(matches * 6, 25)
        
        # AI contribution
        score += ai_score * 20
        
        # Pain points
        if pain_points:
            score += min(len(pain_points) * 4, 15)
        
        return min(max(score, 0), 100)

    def _score_activity(self, members: int, bump_time: Optional[str]) -> tuple[float, float]:
        """Score activity with confidence."""
        score = 50
        confidence = 0.5
        
        # Sweet spot analysis
        if 2000 <= members <= 8000:
            score += 30
            confidence = 0.8
        elif 8000 < members <= 20000:
            score += 25
            confidence = 0.7
        elif 1000 <= members < 2000:
            score += 20
            confidence = 0.7
        elif members > 20000:
            score += 10
            confidence = 0.6
        else:
            confidence = 0.4
        
        # Bump time
        if bump_time:
            confidence = max(confidence, 0.7)
            bump_lower = bump_time.lower()
            if any(x in bump_lower for x in ["minute", "just now"]):
                score += 20
            elif "hour" in bump_lower:
                score += 15
            elif "day" in bump_lower:
                score += 5
        
        return min(max(score, 0), 100), confidence

    def _score_growth(self, members: int, growth_signals: Optional[List[str]]) -> float:
        score = 50
        
        if growth_signals:
            score += min(len(growth_signals) * 12, 35)
        
        # Growing range bonus
        if 1000 <= members <= 15000:
            score += 15
        
        return min(max(score, 0), 100)

    def _score_admin_signals(
        self,
        admin_workload_indicators: Optional[List[str]],
        pain_points: Optional[List[str]],
    ) -> float:
        score = 40
        
        if admin_workload_indicators:
            score += min(len(admin_workload_indicators) * 15, 40)
        
        # Pain points suggest admin overload
        if pain_points:
            manual_work_keywords = ["manual", "manually", "by hand", "tedious", "repetitive"]
            for pain in pain_points:
                if any(kw in pain.lower() for kw in manual_work_keywords):
                    score += 5
        
        return min(max(score, 0), 100)

    def _score_payment_likelihood(
        self,
        niche: Optional[str],
        tags: Optional[List[str]],
        description: Optional[str],
        members: int,
        ai_score: float,
        niche_profile: Optional[NicheProfile],
    ) -> float:
        score = 35
        
        text = f"{niche or ''} {' '.join(tags or [])} {description or ''}".lower()
        
        # Payment signals
        payment_keywords = ["premium", "vip", "paid", "subscription", "patreon", "sponsor", "partner", "official", "verified"]
        matches = sum(1 for kw in payment_keywords if kw in text)
        score += min(matches * 8, 25)
        
        # High-value signals from niche profile
        if niche_profile:
            high_value_matches = sum(1 for sig in niche_profile.high_value_signals if sig in text)
            score += min(high_value_matches * 10, 20)
        
        # Size suggests budget
        if members >= 5000:
            score += 15
        elif members >= 2000:
            score += 10
        
        # AI contribution
        score += ai_score * 10
        
        return min(max(score, 0), 100)

    def _score_niche_fit(
        self,
        detected_niche: NicheCategory,
        niche_profile: Optional[NicheProfile],
    ) -> float:
        """Score how well this niche fits our ideal client profile."""
        # High-value niches we want to prioritize
        high_priority = [NicheCategory.ESPORTS, NicheCategory.CRYPTO_NFT, NicheCategory.BUSINESS]
        medium_priority = [NicheCategory.CONTENT_CREATOR, NicheCategory.EDUCATION]
        
        if detected_niche in high_priority:
            return 90
        elif detected_niche in medium_priority:
            return 70
        elif detected_niche == NicheCategory.GAMING_COMMUNITY:
            return 60
        else:
            return 50

    def _generate_explanation(
        self,
        score: float,
        status: LeadStatus,
        niche: NicheCategory,
        breakdown: dict,
        pain_points: Optional[List[str]],
    ) -> str:
        """Generate human-readable score explanation."""
        top_factors = sorted(
            breakdown.items(),
            key=lambda x: x[1]["weighted"],
            reverse=True
        )[:3]
        
        factors_text = ", ".join(
            f"{k.replace('_', ' ')} ({v['score']:.0f}%)"
            for k, v in top_factors
        )
        
        if status == LeadStatus.HOT:
            return f"🔥 High-intent lead in {niche.value}. Top factors: {factors_text}. Ready for outreach."
        elif status == LeadStatus.WARM:
            return f"🌡️ Promising {niche.value} server. {factors_text}. Worth monitoring."
        elif status == LeadStatus.COLD:
            return f"❄️ Potential in {niche.value} but needs more signals. {factors_text}."
        else:
            return f"⏸️ Low priority. Insufficient signals for {niche.value} automation needs."

    def _generate_approach(
        self,
        status: LeadStatus,
        niche: NicheCategory,
        pain_points: Optional[List[str]],
        suggested_bots: Optional[List[str]],
        outreach_angle: Optional[str],
    ) -> str:
        """Generate recommended outreach approach."""
        if status == LeadStatus.HOT:
            bot_mention = suggested_bots[0] if suggested_bots else "custom automation"
            return f"Direct approach: Lead with solving their #{1 if pain_points else 'main'} pain point. Pitch {bot_mention} with quick demo offer."
        elif status == LeadStatus.WARM:
            return "Soft approach: Join server, observe for 2-3 days, then reach out with specific observation about their workflow."
        else:
            return "Monitor: Add to watchlist, wait for activity spike or explicit automation request."

    def _estimate_deal_size(
        self,
        members: int,
        niche: NicheCategory,
        score: float,
    ) -> str:
        """Estimate potential deal size."""
        base_price = 200
        
        # Size multiplier
        if members >= 10000:
            base_price *= 2.5
        elif members >= 5000:
            base_price *= 1.8
        elif members >= 2000:
            base_price *= 1.4
        
        # Niche multiplier
        niche_multipliers = {
            NicheCategory.CRYPTO_NFT: 2.0,
            NicheCategory.BUSINESS: 2.0,
            NicheCategory.ESPORTS: 1.5,
            NicheCategory.CONTENT_CREATOR: 1.3,
            NicheCategory.EDUCATION: 1.2,
        }
        base_price *= niche_multipliers.get(niche, 1.0)
        
        # Score bonus
        if score >= 85:
            base_price *= 1.3
        
        low = int(base_price * 0.7)
        high = int(base_price * 1.5)
        
        return f"${low:,} - ${high:,}"


def rank_leads(leads: List[LeadScore]) -> List[LeadScore]:
    """
    Intelligently rank leads considering multiple factors.
    Not just by score, but by action priority.
    """
    def priority_key(lead: LeadScore) -> tuple:
        # Priority order: Status, Confidence, Score, Niche value
        status_order = {LeadStatus.HOT: 0, LeadStatus.WARM: 1, LeadStatus.COLD: 2, LeadStatus.IGNORE: 3}
        niche_order = {
            NicheCategory.ESPORTS: 0,
            NicheCategory.CRYPTO_NFT: 0,
            NicheCategory.BUSINESS: 0,
            NicheCategory.CONTENT_CREATOR: 1,
            NicheCategory.EDUCATION: 1,
            NicheCategory.GAMING_COMMUNITY: 2,
        }
        return (
            status_order.get(lead.status, 4),
            -lead.confidence,
            -lead.total_score,
            niche_order.get(lead.detected_niche, 3),
        )
    
    sorted_leads = sorted(leads, key=priority_key)
    
    for i, lead in enumerate(sorted_leads, 1):
        lead.priority_rank = i
    
    return sorted_leads


# Export convenience function
def score_lead(**kwargs) -> LeadScore:
    """Quick function to score a single lead."""
    scorer = IntelligentLeadScorer()
    return scorer.calculate_score(**kwargs)
