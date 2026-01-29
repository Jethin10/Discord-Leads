"""YouTube scraper for Discord server discovery."""

import re
from typing import List, Optional

from bs4 import BeautifulSoup
from loguru import logger

from src.discovery import BaseScraper, DiscoveredServer


class YouTubeScraper(BaseScraper):
    """Scraper for YouTube to find Discord server invites in video descriptions."""

    BASE_URL = "https://www.youtube.com"

    SEARCH_QUERIES = [
        "discord server gaming community",
        "join my discord esports",
        "discord server tournament",
        "new discord server 2024",
        "active discord community",
        "discord server crypto trading",
        "discord server music producer",
        "discord server art community",
    ]

    DISCORD_INVITE_PATTERN = re.compile(
        r"(?:https?://)?(?:www\.)?(?:discord\.gg|discord\.com/invite|discordapp\.com/invite)/([a-zA-Z0-9]+)"
    )

    async def discover(self, keywords: Optional[List[str]] = None) -> List[DiscoveredServer]:
        """
        Discover Discord servers from YouTube video descriptions.
        
        Searches for gaming/community videos and extracts Discord links.
        """
        queries = keywords if keywords else self.SEARCH_QUERIES
        discovered = []
        seen_invites = set()

        page = await self._get_page()

        try:
            for query in queries:
                logger.info(f"[YouTube] Searching for: {query}")
                
                try:
                    servers = await self._search_and_extract(page, query)
                    
                    for server in servers:
                        if server.invite_link not in seen_invites:
                            seen_invites.add(server.invite_link)
                            discovered.append(server)
                            logger.debug(f"[YouTube] Found: {server.name}")
                    
                    await self.random_delay(3, 5)  # Longer delay for YouTube

                except Exception as e:
                    logger.error(f"[YouTube] Error searching '{query}': {e}")
                    continue

        finally:
            await page.close()

        logger.info(f"[YouTube] Total discovered: {len(discovered)} servers")
        return discovered

    async def _search_and_extract(self, page, query: str) -> List[DiscoveredServer]:
        """Search YouTube and extract Discord invites from video descriptions."""
        servers = []
        
        # Navigate to search results
        search_url = f"{self.BASE_URL}/results?search_query={query.replace(' ', '+')}"
        await page.goto(search_url, wait_until="networkidle", timeout=60000)
        await self.random_delay(2, 3)
        
        # Scroll to load more results
        await page.evaluate("window.scrollBy(0, 1000)")
        await self.random_delay(1, 2)
        
        # Get video links from search results
        video_links = await page.query_selector_all("a#video-title")
        
        # Limit to first 10 videos per query
        video_urls = []
        for link in video_links[:10]:
            href = await link.get_attribute("href")
            if href and "/watch?v=" in href:
                video_urls.append(f"{self.BASE_URL}{href}")
        
        # Visit each video and check description
        for video_url in video_urls:
            try:
                server = await self._extract_from_video(page, video_url, query)
                if server:
                    servers.append(server)
            except Exception as e:
                logger.warning(f"[YouTube] Failed to process video: {e}")
                continue
        
        return servers

    async def _extract_from_video(self, page, video_url: str, query: str) -> Optional[DiscoveredServer]:
        """Extract Discord invite from a YouTube video description."""
        await page.goto(video_url, wait_until="networkidle", timeout=30000)
        await self.random_delay(1, 2)
        
        # Try to expand description
        try:
            expand_btn = await page.query_selector("#expand, #description-inline-expander, tp-yt-paper-button#expand")
            if expand_btn:
                await expand_btn.click()
                await self.random_delay(0.5, 1)
        except:
            pass
        
        # Get video title
        title_elem = await page.query_selector("h1.ytd-watch-metadata yt-formatted-string, h1 yt-formatted-string")
        video_title = await title_elem.inner_text() if title_elem else "Unknown Video"
        
        # Get channel name
        channel_elem = await page.query_selector("#channel-name a, #owner #upload-info #channel-name a")
        channel_name = await channel_elem.inner_text() if channel_elem else "Unknown Channel"
        
        # Get description text
        desc_elem = await page.query_selector("#description-inline-expander, #description, ytd-text-inline-expander")
        if not desc_elem:
            return None
        
        description = await desc_elem.inner_text()
        
        # Find Discord invites
        matches = self.DISCORD_INVITE_PATTERN.findall(description)
        
        if not matches:
            return None
        
        # Take the first invite found
        invite_code = matches[0]
        invite_link = f"https://discord.gg/{invite_code}"
        
        return DiscoveredServer(
            name=f"{channel_name}'s Discord",
            invite_link=invite_link,
            source="YouTube",
            members=0,  # Will be validated later
            niche=query.split()[0] if query else "community",
            description=f"From video: {video_title[:100]}",
            tags=["youtube", query.split()[0] if query else "community"],
            raw_data={
                "video_url": video_url,
                "video_title": video_title,
                "channel_name": channel_name,
                "search_query": query,
            },
        )

    async def discover_from_channel(self, channel_url: str) -> Optional[DiscoveredServer]:
        """Extract Discord invite from a specific YouTube channel's about page."""
        page = await self._get_page()
        
        try:
            # Go to channel's about page
            about_url = f"{channel_url}/about" if "/about" not in channel_url else channel_url
            await page.goto(about_url, wait_until="networkidle", timeout=30000)
            await self.random_delay(2, 3)
            
            # Get channel name
            name_elem = await page.query_selector("#channel-name, #text.ytd-channel-name")
            channel_name = await name_elem.inner_text() if name_elem else "Unknown Channel"
            
            # Get all links on the page
            html = await page.content()
            
            matches = self.DISCORD_INVITE_PATTERN.findall(html)
            
            if matches:
                return DiscoveredServer(
                    name=f"{channel_name}'s Discord",
                    invite_link=f"https://discord.gg/{matches[0]}",
                    source="YouTube",
                    members=0,
                    niche="youtube",
                    description=f"From YouTube channel: {channel_name}",
                    tags=["youtube"],
                    raw_data={"channel_url": channel_url, "channel_name": channel_name},
                )
            
            return None
            
        finally:
            await page.close()
