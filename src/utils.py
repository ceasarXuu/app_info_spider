import time
import random

USER_AGENTS = [
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/115.0',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/116.0',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36'
]

def get_random_header():
    """Returns headers with a random User-Agent."""
    return {
        'User-Agent': random.choice(USER_AGENTS)
    }

def get_random_user_agent():
    """Returns a random user agent string."""
    return random.choice(USER_AGENTS)

def random_sleep(min_seconds=1, max_seconds=3):
    """Sleeps for a random amount of time."""
    sleep_time = random.uniform(min_seconds, max_seconds)
    time.sleep(sleep_time)
