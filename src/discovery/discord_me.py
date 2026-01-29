"""Discord.me scraper for Discord server discovery."""

from typing import List, Optional

from bs4 import BeautifulSoup
from loguru import logger

from src.discovery import BaseScraper, DiscoveredServer


class DiscordMeScraper(BaseScraper):
    """Scraper for Discord.me server listing site."""

    BASE_URL = "https://discord.me"

    async def discover(self, keywords: Optional[List[str]] = None) -> List[DiscoveredServer]:
        """Discover servers from Discord.me."""
        keywords = keywords or self.DISCOVERY_KEYWORDS
        discovered = []
        seen_invites = set()

        page = await self._get_page()

        try:
            for keyword in keywords:
                logger.info(f"[Discord.me] Searching for keyword: {keyword}")
                
                url = f"{self.BASE_URL}/servers/search?k={keyword}&sort=popularity"
                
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
                                logger.debug(f"[Discord.me] Found: {server.name} ({server.members} members)")
                                
                except Exception as e:
                    logger.error(f"[Discord.me] Error searching {keyword}: {e}")
                    continue

        finally:
            await page.close()

        logger.info(f"[Discord.me] Total discovered: {len(discovered)} servers")
        return discovered

    def _parse_server_list(self, html: str, keyword: str) -> List[DiscoveredServer]:
        """Parse the server list HTML from Discord.me."""
        soup = BeautifulSoup(html, "lxml")
        servers = []

        # Discord.me uses a different card structure
        server_cards = soup.select(".server-card, .serverCard, [class*='server']")
        
        for card in server_cards:
            try:
                # Server name - try multiple selectors
                name_elem = (
                    card.select_one(".server-name") or 
                    card.select_one("h3") or 
                    card.select_one("[class*='name']")
                )
                name = name_elem.get_text(strip=True) if name_elem else None
                
                if not name:
                    continue

                # Invite link - look for the join button or link
                link_elem = (
                    card.select_one("a[href*='discord']") or
                    card.select_one("a.join-button") or
                    card.select_one("a[class*='join']")
                )
                
                if not link_elem:
                    # Try getting from page slug
                    page_link = card.select_one("a[href*='/server/']")
                    if page_link:
                        invite_link = f"https://discord.me{page_link.get('href')}"
                    else:
                        continue
                else:
                    invite_link = link_elem.get("href", "")

                # Member count
                member_elem = (
                    card.select_one("[class*='member']") or
                    card.select_one("[class*='count']")
                )
                members_text = member_elem.get_text(strip=True) if member_elem else "0"
                members = self.normalize_member_count(members_text)

                # Description
                desc_elem = (
                    card.select_one("[class*='description']") or
                    card.select_one("p")
                )
                description = desc_elem.get_text(strip=True) if desc_elem else None

                # Tags/Categories
                tag_elems = card.select("[class*='tag'], [class*='category']")
                tags = [tag.get_text(strip=True) for tag in tag_elems]

                servers.append(DiscoveredServer(
                    name=name,
                    invite_link=invite_link,
                    source="Discord.me",
                    members=members,
                    niche=keyword,
                    description=description,
                    tags=tags,
                    raw_data={"keyword": keyword},
                ))

            except Exception as e:
                logger.warning(f"[Discord.me] Failed to parse server card: {e}")
                continue

        return servers

    async def discover_featured(self) -> List[DiscoveredServer]:
        """Discover featured servers from Discord.me homepage."""
        discovered = []
        page = await self._get_page()

        try:
            await page.goto(self.BASE_URL, wait_until="networkidle", timeout=30000)
            await self.random_delay(2, 4)
            
            html = await page.content()
            servers = self._parse_server_list(html, "featured")
            
            for server in servers:
                if self.is_valid_member_count(server.members):
                    discovered.append(server)

        finally:
            await page.close()

        return discovered
