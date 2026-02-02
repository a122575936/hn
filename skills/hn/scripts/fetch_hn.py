#!/usr/bin/env python3
"""
Fetch Hacker News front page stories via SOCKS5 proxy.
Extracts titles, links, points, and comment counts.
"""

import sys
import os
from urllib.parse import urljoin
from bs4 import BeautifulSoup

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    try:
        from urllib.request import Request, urlopen
        import socket
        import socks
        HAS_URLOPEN = True
    except ImportError:
        HAS_URLOPEN = False

# SOCKS5 proxy configuration
PROXY_HOST = "127.0.0.1"
PROXY_PORT = 7891
HN_URL = "https://news.ycombinator.com/"

# Allow skipping proxy via environment variable
SKIP_PROXY = os.environ.get("HNSKIPPROXY", "").lower() in ("1", "true", "yes")


def fetch_with_requests():
    """Fetch using requests library."""
    # Use 'socks5h://' for remote DNS resolution (like curl's --socks5-hostname)
    proxies = {
        "http": f"socks5h://{PROXY_HOST}:{PROXY_PORT}",
        "https": f"socks5h://{PROXY_HOST}:{PROXY_PORT}",
    }

    headers = {"User-Agent": "Mozilla/5.0 (compatible; HNFetcher/1.0)"}

    try:
        print(f"Connecting via SOCKS5 proxy {PROXY_HOST}:{PROXY_PORT}...", file=sys.stderr)
        response = requests.get(HN_URL, proxies=proxies, headers=headers, timeout=15)
        response.raise_for_status()
        print("Successfully fetched HN page", file=sys.stderr)
        return response.text
    except Exception as e:
        print(f"Error fetching HN with requests: {type(e).__name__}: {e}", file=sys.stderr)
        raise


def fetch_with_urlopen():
    """Fetch using urllib with socks monkey patch."""
    socks.set_default_proxy(socks.SOCKS5, PROXY_HOST, PROXY_PORT)
    socket.socket = socks.socksocket

    headers = {"User-Agent": "Mozilla/5.0 (compatible; HNFetcher/1.0)"}
    req = Request(HN_URL, headers=headers)

    try:
        print(f"Connecting via SOCKS5 proxy {PROXY_HOST}:{PROXY_PORT}...", file=sys.stderr)
        with urlopen(req, timeout=15) as response:
            html = response.read().decode("utf-8")
        print("Successfully fetched HN page", file=sys.stderr)
        return html
    except Exception as e:
        print(f"Error fetching HN with urllib: {type(e).__name__}: {e}", file=sys.stderr)
        raise


def fetch_hn_front_page():
    """Fetch and parse Hacker News front page."""
    if SKIP_PROXY:
        print("Skipping proxy (HNSKIPPROXY set)", file=sys.stderr)
        if HAS_REQUESTS:
            response = requests.get(HN_URL, headers={"User-Agent": "Mozilla/5.0 (compatible; HNFetcher/1.0)"}, timeout=15)
            response.raise_for_status()
            return response.text
        else:
            raise ImportError("requests library required for non-proxy mode")

    if HAS_REQUESTS:
        return fetch_with_requests()
    elif HAS_URLOPEN:
        return fetch_with_urlopen()
    else:
        raise ImportError("Either requests or pysocks+urllib required")


def parse_hn_stories(html):
    """Parse Hacker News HTML to extract stories."""
    soup = BeautifulSoup(html, "html.parser")

    stories = []

    # HN structure: Each story is in a tr.athing row, followed by a tr with td.subtext
    rows = soup.find_all("tr")
    i = 0
    while i < len(rows):
        row = rows[i]

        # Find story rows with class="athing"
        if "athing" in row.get("class", []):
            # Skip spacers (they have id="spxxxx")
            row_id = row.get("id", "")
            if row_id.startswith("sp"):
                i += 1
                continue

            # Get the next row for subtext
            if i + 1 < len(rows):
                subtext_row = rows[i + 1]

                # Extract title and link
                title_span = row.select_one("span.titleline")
                if title_span:
                    title_link = title_span.select_one("a")
                    if title_link:
                        title = title_link.get_text(strip=True)
                        url = title_link.get("href", "")

                        # Handle relative URLs
                        if url.startswith("item?"):
                            url = urljoin(HN_URL, url)

                        # Extract points and comments from subtext
                        points = 0
                        comments = 0

                        subtext = subtext_row.select_one("td.subtext")
                        if subtext:
                            # Get points
                            score_span = subtext.select_one("span.score")
                            if score_span:
                                points_str = score_span.get_text()
                                try:
                                    points = int(points_str.split()[0])
                                except (ValueError, IndexError):
                                    pass

                            # Get comments
                            links = subtext.select("a")
                            for link in links:
                                link_text = link.get_text(strip=True).lower()
                                if "comment" in link_text:
                                    try:
                                        comments = int(link_text.split()[0])
                                    except (ValueError, IndexError):
                                        pass
                                    break

                        stories.append({
                            "title": title,
                            "url": url,
                            "points": points,
                            "comments": comments,
                        })
        i += 1

    return stories


def format_stories(stories, limit=30):
    """Format stories for display, ranked by points."""
    if not stories:
        return "No stories found."

    # Filter valid stories (those with titles and points)
    valid_stories = [s for s in stories if isinstance(s, dict) and s.get("title") and s.get("points", 0) > 0]

    if not valid_stories:
        return "No valid stories found with points."

    print(f"Parsed {len(valid_stories)} valid stories", file=sys.stderr)

    # Sort by points descending
    sorted_stories = sorted(valid_stories, key=lambda x: x["points"], reverse=True)
    # Apply limit
    sorted_stories = sorted_stories[:limit]

    output = []
    for i, story in enumerate(sorted_stories, 1):
        output.append(f"{i}. [{story['points']} pts, {story['comments']} comments]")
        output.append(f"   {story['title']}")
        output.append(f"   {story['url']}")
        output.append("")

    return "\n".join(output)


if __name__ == "__main__":
    html = fetch_hn_front_page()
    stories = parse_hn_stories(html)

    # Parse arguments
    limit = 30

    for arg in sys.argv[1:]:
        if arg.startswith("--limit="):
            try:
                limit = int(arg.split("=")[1])
            except ValueError:
                pass

    print(format_stories(stories, limit=limit))
