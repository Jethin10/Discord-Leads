"""DiscordServers.com scraper for Discord server discovery."""

from typing import List, Optional

from bs4 import BeautifulSoup
from loguru import logger

from src.discovery import BaseScraper, DiscoveredServer


class DiscordServersScraper(BaseScraper):
    """Scraper for DiscordServers.com listing site."""

    BASE_URL = "https://discordservers.com"

    # Category slugs for DiscordServers.com
    CATEGORIES = [
        "gaming", "music", "entertainment", "technology",
        "education", "crypto", "art", "anime",
        "social", "sports", "community", "roleplay",
    ]

    async def discover(self, keywords: Optional[List[str]] = None) -> List[DiscoveredServer]:
        """Discover servers from DiscordServers.com."""
        discovered = []
        seen_invites = set()

        page = await self._get_page()

        try:
            # Search by categories and keywords
            categories_to_search = keywords if keywords else self.CATEGORIES
            
            for category in categories_to_search:
                logger.info(f"[DiscordServers] Searching category: {category}")
                
                url = f"{self.BASE_URL}/browse/{category}"
                
                try:
                    await page.goto(url, wait_until="networkidle", timeout=30000)
                    await self.random_delay(2, 4)
                    
                    html = await page.content()
                    servers = self._parse_server_list(html, category)
                    
                    for server in servers:
                        if server.invite_link not in seen_invites:
                            if self.is_valid_member_count(server.members):
                                seen_invites.add(server.invite_link)
                                discovered.append(server)
                                logger.debug(f"[DiscordServers] Found: {server.name} ({server.members} members)")
                                
                except Exception as e:
                    logger.error(f"[DiscordServers] Error on category {category}: {e}")
                    continue

        finally:
            await page.close()

        logger.info(f"[DiscordServers] Total discovered: {len(discovered)} servers")
        return discovered

    def _parse_server_list(self, html: str, category: str) -> List[DiscoveredServer]:
        """Parse the server list HTML."""
        soup = BeautifulSoup(html, "lxml")
        servers = []

        # Find server cards - try multiple common patterns
        server_cards = soup.select(
            ".server-card, .listing-card, [class*='server-item'], "
            "[class*='server-listing'], article, .card"
        )
        
        for card in server_cards:
            try:
                # Server name
                name_elem = (
                    card.select_one("h2, h3, h4") or
                    card.select_one("[class*='name']") or
                    card.select_one("[class*='title']")
                )
                name = name_elem.get_text(strip=True) if name_elem else None
                
                if not name or len(name) < 2:
                    continue

                # Invite link
                link_elem = card.select_one("a[href*='discord']")
                if not link_elem:
                    # Try finding the server page link
                    server_link = card.select_one("a[href*='/server/']")
                    if server_link:
                        invite_link = f"{self.BASE_URL}{server_link.get('href')}"
                    else:
                        continue
                else:
                    invite_link = link_elem.get("href", "")

                # Member count
                member_elem = card.select_one("[class*='member'], [class*='count']")
                members_text = member_elem.get_text(strip=True) if member_elem else "0"
                members = self.normalize_member_count(members_text)

                # Description
                desc_elem = card.select_one("[class*='description'], [class*='desc'], p")
                description = desc_elem.get_text(strip=True) if desc_elem else None

                # Tags
                tag_elems = card.select("[class*='tag'], [class*='badge']")
                tags = [tag.get_text(strip=True) for tag in tag_elems if tag.get_text(strip=True)]

                servers.append(DiscoveredServer(
                    name=name,
                    invite_link=invite_link,
                    source="DiscordServers",
                    members=members,
                    niche=category,
                    description=description,
                    tags=tags,
                    raw_data={"category": category},
                ))

            except Exception as e:
                logger.warning(f"[DiscordServers] Failed to parse card: {e}")
                continue

        return servers

    async def discover_top(self) -> List[DiscoveredServer]:
        """Discover top/popular servers."""
        discovered = []
        page = await self._get_page()

        try:
            url = f"{self.BASE_URL}/browse/top"
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await self.random_delay(2, 4)
            
            html = await page.content()
            servers = self._parse_server_list(html, "top")
            
            for server in servers:
                if self.is_valid_member_count(server.members):
                    discovered.append(server)

        finally:
            await page.close()

        return discovered
