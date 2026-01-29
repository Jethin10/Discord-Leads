"""Base scraper class with common functionality."""

import asyncio
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional

import httpx
from loguru import logger
from playwright.async_api import async_playwright, Browser, Page
from tenacity import retry, stop_after_attempt, wait_exponential


@dataclass
class DiscoveredServer:
    """Data class for discovered Discord servers."""
    
    name: str
    invite_link: str
    source: str
    members: int = 0
    niche: Optional[str] = None
    description: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    bump_time: Optional[str] = None
    raw_data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "invite_link": self.invite_link,
            "source": self.source,
            "members": self.members,
            "niche": self.niche,
            "description": self.description,
            "tags": self.tags,
            "bump_time": self.bump_time,
            "raw_data": self.raw_data,
        }


class BaseScraper(ABC):
    """Base class for all Discord server scrapers."""

    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    ]

    DISCOVERY_KEYWORDS = [
        "gaming", "esports", "tournament", "competitive",
        "crypto", "nft", "trading", "community",
        "music", "art", "creative", "content",
        "roleplay", "anime", "social", "tech",
    ]

    def __init__(self, min_members: int = 500, max_members: int = 50000):
        self.min_members = min_members
        self.max_members = max_members
        self.browser: Optional[Browser] = None
        self.http_client: Optional[httpx.AsyncClient] = None

    @property
    def source_name(self) -> str:
        """Return the source name for this scraper."""
        return self.__class__.__name__.replace("Scraper", "")

    def get_random_user_agent(self) -> str:
        """Get a random user agent string."""
        return random.choice(self.USER_AGENTS)

    async def _init_browser(self) -> Browser:
        """Initialize Playwright browser."""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        return self.browser

    async def _get_page(self) -> Page:
        """Get a new browser page with random user agent."""
        if not self.browser:
            await self._init_browser()
        
        context = await self.browser.new_context(
            user_agent=self.get_random_user_agent(),
            viewport={"width": 1920, "height": 1080},
        )
        return await context.new_page()

    async def _init_http_client(self) -> httpx.AsyncClient:
        """Initialize async HTTP client."""
        self.http_client = httpx.AsyncClient(
            headers={"User-Agent": self.get_random_user_agent()},
            timeout=30.0,
            follow_redirects=True,
        )
        return self.http_client

    async def close(self):
        """Clean up resources."""
        if self.browser:
            await self.browser.close()
        if self.http_client:
            await self.http_client.aclose()

    async def random_delay(self, min_sec: float = 1.0, max_sec: float = 3.0):
        """Add random delay to avoid detection."""
        await asyncio.sleep(random.uniform(min_sec, max_sec))

    def is_valid_member_count(self, count: int) -> bool:
        """Check if member count is within configured range."""
        return self.min_members <= count <= self.max_members

    def extract_invite_code(self, url: str) -> Optional[str]:
        """Extract Discord invite code from URL."""
        import re
        patterns = [
            r"discord\.gg/([a-zA-Z0-9]+)",
            r"discord\.com/invite/([a-zA-Z0-9]+)",
            r"discordapp\.com/invite/([a-zA-Z0-9]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    def normalize_member_count(self, text: str) -> int:
        """Convert member count text to integer (e.g., '1.2K' -> 1200)."""
        import re
        text = text.strip().upper().replace(",", "").replace(" ", "")
        
        if not text:
            return 0
        
        multipliers = {"K": 1000, "M": 1000000}
        
        match = re.match(r"([\d.]+)([KM])?", text)
        if match:
            number = float(match.group(1))
            suffix = match.group(2)
            if suffix:
                number *= multipliers.get(suffix, 1)
            return int(number)
        
        try:
            return int(text)
        except ValueError:
            return 0

    @abstractmethod
    async def discover(self, keywords: Optional[List[str]] = None) -> List[DiscoveredServer]:
        """
        Discover Discord servers.
        
        Args:
            keywords: Optional list of keywords to search for.
                     If None, uses default DISCOVERY_KEYWORDS.
        
        Returns:
            List of discovered servers.
        """
        pass

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def validate_invite(self, invite_code: str) -> Optional[dict]:
        """
        Validate a Discord invite link using Discord's API.
        
        Returns invite info if valid, None if invalid.
        """
        if not self.http_client:
            await self._init_http_client()
        
        try:
            response = await self.http_client.get(
                f"https://discord.com/api/v10/invites/{invite_code}?with_counts=true"
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Failed to validate invite {invite_code}: {e}")
            return None
