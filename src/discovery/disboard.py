"""Disboard.org scraper for Discord server discovery."""

from typing import List, Optional

from bs4 import BeautifulSoup
from loguru import logger

from src.discovery import BaseScraper, DiscoveredServer


class DisboardScraper(BaseScraper):
    """Scraper for Disboard.org - the largest Discord server listing site."""

    BASE_URL = "https://disboard.org"

    async def discover(self, keywords: Optional[List[str]] = None) -> List[DiscoveredServer]:
        """
        Discover servers from Disboard.org.
        
        Searches by keywords and extracts server listings.
        """
        keywords = keywords or self.DISCOVERY_KEYWORDS
        discovered = []
        seen_invites = set()

        page = await self._get_page()

        try:
            for keyword in keywords:
                logger.info(f"[Disboard] Searching for keyword: {keyword}")
                
                # Search up to 3 pages per keyword
                for page_num in range(1, 4):
                    url = f"{self.BASE_URL}/servers/tag/{keyword}?sort=-member_count"
                    if page_num > 1:
                        url += f"&page={page_num}"
                    
                    try:
                        await page.goto(url, wait_until="networkidle", timeout=30000)
                        await self.random_delay(2, 4)
                        
                        html = await page.content()
                        servers = self._parse_server_list(html, keyword)
                        
                        for server in servers:
                            if server.invite_link not in seen_invites:
                                if self.is_valid_member_count(server.members):
                                    seen_invites.add(server.invite_link)
                                    discovered.append(server)
                                    logger.debug(f"[Disboard] Found: {server.name} ({server.members} members)")
                        
                        # If we found fewer than 10 servers, no more pages
                        if len(servers) < 10:
                            break
                            
                    except Exception as e:
                        logger.error(f"[Disboard] Error on page {page_num} for {keyword}: {e}")
                        break

        finally:
            await page.close()

        logger.info(f"[Disboard] Total discovered: {len(discovered)} servers")
        return discovered

    def _parse_server_list(self, html: str, keyword: str) -> List[DiscoveredServer]:
        """Parse the server list HTML."""
        soup = BeautifulSoup(html, "lxml")
        servers = []

        server_cards = soup.select(".server-card")
        
        for card in server_cards:
            try:
                # Server name
                name_elem = card.select_one(".server-name a")
                name = name_elem.get_text(strip=True) if name_elem else None
                
                if not name:
                    continue

                # Invite link
                join_btn = card.select_one(".server-join a")
                invite_link = join_btn.get("href") if join_btn else None
                
                if not invite_link:
                    continue
                
                # Normalize invite link
                if invite_link.startswith("/"):
                    invite_link = f"https://discord.gg/{invite_link.split('/')[-1]}"

                # Member count
                member_elem = card.select_one(".server-members")
                members_text = member_elem.get_text(strip=True) if member_elem else "0"
                members = self.normalize_member_count(members_text.replace("members", "").strip())

                # Description
                desc_elem = card.select_one(".server-description")
                description = desc_elem.get_text(strip=True) if desc_elem else None

                # Tags
                tag_elems = card.select(".server-tag")
                tags = [tag.get_text(strip=True) for tag in tag_elems]

                # Bump time (activity indicator)
                bump_elem = card.select_one(".server-bumped")
                bump_time = bump_elem.get_text(strip=True) if bump_elem else None

                servers.append(DiscoveredServer(
                    name=name,
                    invite_link=invite_link,
                    source="Disboard",
                    members=members,
                    niche=keyword,
                    description=description,
                    tags=tags,
                    bump_time=bump_time,
                    raw_data={"keyword": keyword},
                ))

            except Exception as e:
                logger.warning(f"[Disboard] Failed to parse server card: {e}")
                continue

        return servers

    async def discover_trending(self) -> List[DiscoveredServer]:
        """Discover trending/popular servers (most active)."""
        discovered = []
        page = await self._get_page()

        try:
            url = f"{self.BASE_URL}/servers?sort=-bumped"
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await self.random_delay(2, 4)
            
            html = await page.content()
            servers = self._parse_server_list(html, "trending")
            
            for server in servers:
                if self.is_valid_member_count(server.members):
                    discovered.append(server)

        finally:
            await page.close()

        return discovered
