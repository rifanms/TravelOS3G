import urllib.robotparser
from typing import Optional
from functools import lru_cache


class RobotsChecker:
    def __init__(self):
        self._parsers = {}
    
    @lru_cache(maxsize=32)
    def can_fetch(self, url: str, user_agent: str = '*') -> bool:
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            base_url = f'{parsed.scheme}://{parsed.netloc}'
            robots_url = f'{base_url}/robots.txt'
            
            if base_url not in self._parsers:
                rp = urllib.robotparser.RobotFileParser()
                rp.set_url(robots_url)
                try:
                    rp.read()
                    self._parsers[base_url] = rp
                except:
                    return True
            
            return self._parsers[base_url].can_fetch(user_agent, url)
        except:
            return True


robots_checker = RobotsChecker()

