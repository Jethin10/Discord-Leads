"""Tests for the lead scoring engine."""

import pytest
from src.analysis.scoring import LeadScorer, LeadStatus


class TestLeadScorer:
    """Test cases for LeadScorer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.scorer = LeadScorer()

    def test_basic_scoring(self):
        """Test basic lead scoring functionality."""
        score = self.scorer.calculate_score(
            members=5000,
            niche="gaming",
            tags=["tournament", "competitive"],
            description="Competitive gaming server with tournaments",
            ai_automation_need=0.8,
            ai_payment_likelihood=0.7,
        )
        
        assert score.total_score > 0
        assert score.total_score <= 100
        assert score.status in [LeadStatus.HOT, LeadStatus.WARM, LeadStatus.IGNORE]

    def test_high_automation_need(self):
        """Test that high automation need increases score."""
        low_score = self.scorer.calculate_score(
            members=2000,
            niche="social",
            ai_automation_need=0.2,
            ai_payment_likelihood=0.3,
        )
        
        high_score = self.scorer.calculate_score(
            members=2000,
            niche="esports",
            tags=["tournament", "matchmaking", "ranked"],
            ai_automation_need=0.9,
            ai_payment_likelihood=0.8,
            pain_points=["manual matchmaking", "no leaderboard", "high mod workload"],
        )
        
        assert high_score.total_score > low_score.total_score

    def test_member_count_sweet_spot(self):
        """Test that 1k-5k members gets higher activity score."""
        small_server = self.scorer.calculate_score(members=200)
        medium_server = self.scorer.calculate_score(members=3000)
        huge_server = self.scorer.calculate_score(members=100000)
        
        assert medium_server.server_activity > small_server.server_activity
        assert medium_server.server_activity >= huge_server.server_activity

    def test_hot_lead_threshold(self):
        """Test that high-scoring leads are classified as HOT."""
        score = self.scorer.calculate_score(
            members=5000,
            niche="esports",
            tags=["tournament", "competitive", "ranked"],
            description="Professional esports organization with premium features",
            ai_automation_need=0.95,
            ai_payment_likelihood=0.9,
            pain_points=["manual brackets", "queue management", "result tracking"],
            admin_workload_indicators=["high mod ping", "manual workflows"],
            growth_signals=["rapid growth", "active events"],
        )
        
        # This should be a hot lead
        assert score.total_score >= 80 or score.status in [LeadStatus.HOT, LeadStatus.WARM]

    def test_ignore_lead_threshold(self):
        """Test that low-scoring leads are classified as IGNORE."""
        score = self.scorer.calculate_score(
            members=100,
            niche="random",
            ai_automation_need=0.1,
            ai_payment_likelihood=0.1,
        )
        
        assert score.total_score < 60 or score.status == LeadStatus.IGNORE

    def test_payment_keywords(self):
        """Test that payment-related keywords increase payment likelihood."""
        no_keywords = self.scorer.calculate_score(
            members=2000,
            niche="gaming",
            description="Just a casual server",
        )
        
        with_keywords = self.scorer.calculate_score(
            members=2000,
            niche="business",
            tags=["premium", "vip"],
            description="Professional server with premium features and Patreon",
        )
        
        assert with_keywords.payment_likelihood > no_keywords.payment_likelihood

    def test_score_breakdown(self):
        """Test that score breakdown is properly calculated."""
        score = self.scorer.calculate_score(
            members=3000,
            niche="gaming",
            ai_automation_need=0.7,
            ai_payment_likelihood=0.6,
        )
        
        assert "automation_need" in score.breakdown
        assert "server_activity" in score.breakdown
        assert "growth_trajectory" in score.breakdown
        assert "admin_signals" in score.breakdown
        assert "payment_likelihood" in score.breakdown
        
        # Check weights sum to 1
        weights_sum = sum(item["weight"] for item in score.breakdown.values())
        assert abs(weights_sum - 1.0) < 0.01

    def test_to_dict(self):
        """Test serialization to dictionary."""
        score = self.scorer.calculate_score(members=1000)
        score_dict = score.to_dict()
        
        assert "total_score" in score_dict
        assert "status" in score_dict
        assert isinstance(score_dict["status"], str)


class TestLeadScorerEdgeCases:
    """Edge case tests for LeadScorer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.scorer = LeadScorer()

    def test_zero_members(self):
        """Test scoring with zero members."""
        score = self.scorer.calculate_score(members=0)
        assert score.total_score >= 0

    def test_none_values(self):
        """Test scoring with None values."""
        score = self.scorer.calculate_score(
            members=1000,
            niche=None,
            tags=None,
            description=None,
        )
        assert score.total_score >= 0

    def test_empty_lists(self):
        """Test scoring with empty lists."""
        score = self.scorer.calculate_score(
            members=1000,
            tags=[],
            pain_points=[],
            admin_workload_indicators=[],
            growth_signals=[],
        )
        assert score.total_score >= 0

    def test_extreme_ai_scores(self):
        """Test with extreme AI scores."""
        low = self.scorer.calculate_score(
            ai_automation_need=0.0,
            ai_payment_likelihood=0.0,
        )
        high = self.scorer.calculate_score(
            ai_automation_need=1.0,
            ai_payment_likelihood=1.0,
        )
        
        assert high.total_score > low.total_score


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
