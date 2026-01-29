"""Reddit scraper for Discord server discovery."""

import re
from typing import List, Optional

from loguru import logger

from src.discovery import BaseScraper, DiscoveredServer


class RedditScraper(BaseScraper):
    """Scraper for Reddit to find Discord server invites."""

    SUBREDDITS = [
        "discordservers",
        "discordapp",
        "gaming",
        "esports",
        "competitivegaming",
        "gamedev",
        "indiegaming",
        "cryptocurrency",
        "NFT",
    ]

    DISCORD_INVITE_PATTERN = re.compile(
        r"(?:https?://)?(?:www\.)?(?:discord\.gg|discord\.com/invite|discordapp\.com/invite)/([a-zA-Z0-9]+)"
    )

    def __init__(self, *args, reddit_client_id: str = None, reddit_client_secret: str = None, 
                 reddit_user_agent: str = "DC-Intel/1.0", **kwargs):
        super().__init__(*args, **kwargs)
        self.reddit_client_id = reddit_client_id
        self.reddit_client_secret = reddit_client_secret
        self.reddit_user_agent = reddit_user_agent
        self._reddit = None

    def _get_reddit_client(self):
        """Initialize PRAW Reddit client."""
        if self._reddit is None:
            try:
                import praw
                self._reddit = praw.Reddit(
                    client_id=self.reddit_client_id,
                    client_secret=self.reddit_client_secret,
                    user_agent=self.reddit_user_agent,
                )
            except Exception as e:
                logger.error(f"[Reddit] Failed to initialize PRAW: {e}")
                return None
        return self._reddit

    async def discover(self, keywords: Optional[List[str]] = None) -> List[DiscoveredServer]:
        """
        Discover Discord servers from Reddit posts.
        
        Uses PRAW to search subreddits for Discord invite links.
        """
        if not self.reddit_client_id or not self.reddit_client_secret:
            logger.warning("[Reddit] No Reddit API credentials configured, skipping")
            return []

        reddit = self._get_reddit_client()
        if not reddit:
            return []

        discovered = []
        seen_invites = set()
        subreddits = keywords if keywords else self.SUBREDDITS

        for subreddit_name in subreddits:
            logger.info(f"[Reddit] Searching r/{subreddit_name}")
            
            try:
                subreddit = reddit.subreddit(subreddit_name)
                
                # Search recent posts (hot and new)
                for submission in list(subreddit.hot(limit=50)) + list(subreddit.new(limit=50)):
                    servers = self._extract_servers_from_post(submission)
                    
                    for server in servers:
                        if server.invite_link not in seen_invites:
                            seen_invites.add(server.invite_link)
                            discovered.append(server)
                            logger.debug(f"[Reddit] Found invite in r/{subreddit_name}: {server.invite_link}")

                await self.random_delay(1, 2)  # Rate limiting

            except Exception as e:
                logger.error(f"[Reddit] Error on r/{subreddit_name}: {e}")
                continue

        logger.info(f"[Reddit] Total discovered: {len(discovered)} servers")
        return discovered

    def _extract_servers_from_post(self, submission) -> List[DiscoveredServer]:
        """Extract Discord servers from a Reddit submission."""
        servers = []
        
        # Combine title, selftext, and URL for searching
        text_to_search = f"{submission.title} {submission.selftext or ''} {submission.url or ''}"
        
        # Find all Discord invites
        matches = self.DISCORD_INVITE_PATTERN.findall(text_to_search)
        
        for invite_code in matches:
            invite_link = f"https://discord.gg/{invite_code}"
            
            # Try to extract server name from post title or use generic
            name = self._extract_server_name(submission.title) or f"Discord Server ({invite_code})"
            
            servers.append(DiscoveredServer(
                name=name,
                invite_link=invite_link,
                source="Reddit",
                members=0,  # Will be validated later
                niche=submission.subreddit.display_name,
                description=submission.title[:200] if submission.title else None,
                tags=[submission.subreddit.display_name],
                raw_data={
                    "subreddit": submission.subreddit.display_name,
                    "post_id": submission.id,
                    "post_title": submission.title,
                    "post_score": submission.score,
                    "post_url": submission.url,
                },
            ))
        
        return servers

    def _extract_server_name(self, title: str) -> Optional[str]:
        """Try to extract a server name from the post title."""
        # Common patterns like "[Server Name] ..." or "Server Name - ..."
        patterns = [
            r"\[([^\]]+)\]",  # [Server Name]
            r"\"([^\"]+)\"",  # "Server Name"
            r"'([^']+)'",    # 'Server Name'
            r"^([^-|:]+)",   # Server Name - ...
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title)
            if match:
                name = match.group(1).strip()
                if len(name) >= 3 and len(name) <= 50:
                    return name
        
        return None

    async def discover_from_search(self, query: str, limit: int = 100) -> List[DiscoveredServer]:
        """Search all of Reddit for Discord server invites."""
        reddit = self._get_reddit_client()
        if not reddit:
            return []

        discovered = []
        seen_invites = set()

        try:
            # Search for posts containing Discord invites
            for submission in reddit.subreddit("all").search(
                f"{query} discord.gg", limit=limit, sort="relevance"
            ):
                servers = self._extract_servers_from_post(submission)
                
                for server in servers:
                    if server.invite_link not in seen_invites:
                        seen_invites.add(server.invite_link)
                        discovered.append(server)

        except Exception as e:
            logger.error(f"[Reddit] Search error for '{query}': {e}")

        return discovered
