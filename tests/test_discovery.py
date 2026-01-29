"""Tests for discovery scrapers."""

import pytest
from unittest.mock import AsyncMock, patch

from src.discovery import BaseScraper, DiscoveredServer


class TestBaseScraper:
    """Test cases for BaseScraper utility methods."""

    def setup_method(self):
        """Set up test fixtures."""
        # Create a concrete implementation for testing
        class TestScraper(BaseScraper):
            async def discover(self, keywords=None):
                return []
        
        self.scraper = TestScraper()

    def test_normalize_member_count_simple(self):
        """Test simple number parsing."""
        assert self.scraper.normalize_member_count("1000") == 1000
        assert self.scraper.normalize_member_count("5000") == 5000

    def test_normalize_member_count_with_commas(self):
        """Test parsing numbers with commas."""
        assert self.scraper.normalize_member_count("1,000") == 1000
        assert self.scraper.normalize_member_count("10,000") == 10000

    def test_normalize_member_count_k_suffix(self):
        """Test parsing K suffix."""
        assert self.scraper.normalize_member_count("1K") == 1000
        assert self.scraper.normalize_member_count("1.5K") == 1500
        assert self.scraper.normalize_member_count("10K") == 10000
        assert self.scraper.normalize_member_count("5.5k") == 5500

    def test_normalize_member_count_m_suffix(self):
        """Test parsing M suffix."""
        assert self.scraper.normalize_member_count("1M") == 1000000
        assert self.scraper.normalize_member_count("1.5M") == 1500000

    def test_normalize_member_count_with_text(self):
        """Test parsing numbers with surrounding text."""
        assert self.scraper.normalize_member_count("1.5K members") == 1500

    def test_normalize_member_count_empty(self):
        """Test empty string handling."""
        assert self.scraper.normalize_member_count("") == 0
        assert self.scraper.normalize_member_count("   ") == 0

    def test_extract_invite_code_discord_gg(self):
        """Test extracting invite codes from discord.gg."""
        assert self.scraper.extract_invite_code("https://discord.gg/abc123") == "abc123"
        assert self.scraper.extract_invite_code("discord.gg/xyz789") == "xyz789"

    def test_extract_invite_code_discord_com(self):
        """Test extracting invite codes from discord.com."""
        assert self.scraper.extract_invite_code("https://discord.com/invite/abc123") == "abc123"

    def test_extract_invite_code_discordapp(self):
        """Test extracting invite codes from discordapp.com."""
        assert self.scraper.extract_invite_code("https://discordapp.com/invite/abc123") == "abc123"

    def test_extract_invite_code_none(self):
        """Test that invalid URLs return None."""
        assert self.scraper.extract_invite_code("https://google.com") is None
        assert self.scraper.extract_invite_code("random text") is None

    def test_is_valid_member_count(self):
        """Test member count validation."""
        assert self.scraper.is_valid_member_count(1000) is True
        assert self.scraper.is_valid_member_count(10000) is True
        assert self.scraper.is_valid_member_count(100) is False
        assert self.scraper.is_valid_member_count(100000) is False


class TestDiscoveredServer:
    """Test cases for DiscoveredServer dataclass."""

    def test_to_dict(self):
        """Test serialization to dictionary."""
        server = DiscoveredServer(
            name="Test Server",
            invite_link="https://discord.gg/test",
            source="Test",
            members=1000,
            niche="gaming",
            description="A test server",
            tags=["test", "gaming"],
        )
        
        result = server.to_dict()
        
        assert result["name"] == "Test Server"
        assert result["invite_link"] == "https://discord.gg/test"
        assert result["source"] == "Test"
        assert result["members"] == 1000
        assert result["niche"] == "gaming"
        assert "gaming" in result["tags"]

    def test_default_values(self):
        """Test default values are set correctly."""
        server = DiscoveredServer(
            name="Minimal",
            invite_link="https://discord.gg/min",
            source="Test",
        )
        
        assert server.members == 0
        assert server.niche is None
        assert server.tags == []
        assert server.raw_data == {}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
