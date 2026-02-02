#!/usr/bin/env python3
"""
Fetch Hacker News front page stories via SOCKS5 proxy.
Extracts titles, links, points, and comment counts.
Also supports fetching item details (comments).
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


def fetch_hn_item_page(item_id):
    """Fetch a Hacker News item page by ID."""
    item_url = f"{HN_URL}item?id={item_id}"

    if SKIP_PROXY:
        print("Skipping proxy (HNSKIPPROXY set)", file=sys.stderr)
        if HAS_REQUESTS:
            response = requests.get(item_url, headers={"User-Agent": "Mozilla/5.0 (compatible; HNFetcher/1.0)"}, timeout=15)
            response.raise_for_status()
            return response.text
        else:
            raise ImportError("requests library required for non-proxy mode")

    if HAS_REQUESTS:
        proxies = {
            "http": f"socks5h://{PROXY_HOST}:{PROXY_PORT}",
            "https": f"socks5h://{PROXY_HOST}:{PROXY_PORT}",
        }
        headers = {"User-Agent": "Mozilla/5.0 (compatible; HNFetcher/1.0)"}
        response = requests.get(item_url, proxies=proxies, headers=headers, timeout=15)
        response.raise_for_status()
        return response.text
    elif HAS_URLOPEN:
        socks.set_default_proxy(socks.SOCKS5, PROXY_HOST, PROXY_PORT)
        socket.socket = socks.socksocket
        headers = {"User-Agent": "Mozilla/5.0 (compatible; HNFetcher/1.0)"}
        req = Request(item_url, headers=headers)
        with urlopen(req, timeout=15) as response:
            return response.read().decode("utf-8")
    else:
        raise ImportError("Either requests or pysocks+urllib required")


def parse_hn_item_detail(html):
    """Parse Hacker News item page to extract details and comments."""
    soup = BeautifulSoup(html, "html.parser")

    # Find the main item row
    item_row = soup.select_one("tr.athing")

    if not item_row:
        return None

    # Extract title and link
    title_span = item_row.select_one("span.titleline")
    title = ""
    url = ""

    if title_span:
        title_link = title_span.select_one("a")
        if title_link:
            title = title_link.get_text(strip=True)
            url = title_link.get("href", "")
            if url.startswith("item?"):
                url = urljoin(HN_URL, url)

    # Extract subtext points and comments count
    if item_row.next_sibling and item_row.next_sibling.name == "tr":
        subtext = item_row.next_sibling.select_one("td.subtext")
        points = 0
        user = ""
        time = ""
        comments_count = 0

        if subtext:
            score_span = subtext.select_one("span.score")
            if score_span:
                try:
                    points = int(score_span.get_text().split()[0])
                except (ValueError, IndexError):
                    pass

            links = subtext.select("a")
            for link in links:
                href = link.get("href", "")
                text = link.get_text(strip=True)

                if "user" in href:
                    user = text
                elif "ago" in text:
                    time = text
                elif "comment" in text.lower():
                    try:
                        comments_count = int(text.split()[0])
                    except (ValueError, IndexError):
                        pass

    # Extract comments
    comments = []
    comment_rows = soup.select("tr.athing.comtr")

    for comment_row in comment_rows:
        comment_ind = comment_row.select_one("td.ind")
        if comment_ind:
            indent_level = len(comment_ind.get("indent", "").replace("indent", "").strip().split()) if comment_ind.get("indent") else 0
        else:
            indent_level = 0

        comment_text = comment_row.select_one("div.comment")
        if comment_text:
            # Clean up HTML entities and extra whitespace
            text = comment_text.get_text(separator=" ", strip=True)
            text = " ".join(text.split())  # Normalize whitespace

            # Get comment author and time (in the same row, before the comment text)
            subtext = comment_row.select_one("td.subtext")
            if subtext:
                author_links = subtext.select("a.hnuser")
                author = author_links[0].get_text(strip=True) if author_links else ""
                time_links = subtext.select("a")
                comment_time = ""
                for link in time_links:
                    link_text = link.get_text(strip=True)
                    if "ago" in link_text:
                        comment_time = link_text
                        break
            else:
                author = ""
                comment_time = ""

            comments.append({
                "author": author,
                "time": comment_time,
                "text": text,
                "indent": indent_level
            })

    return {
        "title": title,
        "url": url if not url.startswith("https://news.ycombinator.com/item") else "",
        "points": points,
        "user": user,
        "time": time,
        "comments_count": comments_count,
        "comments": comments
    }


def get_hn_item_detail(item_id):
    """Fetch and parse HN item detail."""
    html = fetch_hn_item_page(item_id)
    return parse_hn_item_detail(html)


def format_item_detail(item):
    """Format item detail for display."""
    if not item:
        return "Unable to fetch item details."

    output = []
    output.append(f"标题: {item['title']}")
    output.append(f"链接: {item['url'] if item['url'] else '(无外链)'}")
    output.append(f"👍 {item['points']} points | 💬 {item['comments_count']} comments")
    output.append(f"作者: {item['user']}")
    output.append(f"时间: {item['time']}")
    output.append("")

    if item['comments']:
        output.append("--- 评论 ---")

        for comment in item['comments']:
            indent = "  " * comment['indent']
            if comment['author']:
                output.append(f"{indent}{comment['author']} ({comment['time']}):")
            output.append(f"{indent}{comment['text']}")
            output.append("")
    else:
        output.append("(暂无评论)")

    return "\n".join(output)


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
                            "id": row_id,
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
        output.append(f"{i}. [{story['points']} pts, {story['comments']} comments] (ID: {story['id']})")
        output.append(f"   {story['title']}")
        output.append(f"   {story['url']}")
        output.append("")

    return "\n".join(output)


if __name__ == "__main__":
    # Parse arguments
    item_id = None
    limit = 30

    for arg in sys.argv[1:]:
        if arg.startswith("--item="):
            item_id = arg.split("=")[1]
        elif arg.startswith("--limit="):
            try:
                limit = int(arg.split("=")[1])
            except ValueError:
                pass
        elif arg == "--help" or arg == "-h":
            print("Hacker News Fetcher")
            print("")
            print("Usage:")
            print("  python3 fetch_hn.py [--limit=N]       - Fetch front page stories")
            print("  python3 fetch_hn.py --item=ID         - Fetch item details")
            print("")
            print("Options:")
            print("  --item=ID    Fetch specific item by ID")
            print("  --limit=N    Limit number of stories (default: 30)")
            print("  --help, -h   Show this help")
            sys.exit(0)

    # Fetch item details or front page
    if item_id:
        detail = get_hn_item_detail(item_id)
        print(format_item_detail(detail))
    else:
        html = fetch_hn_front_page()
        stories = parse_hn_stories(html)
        print(format_stories(stories, limit=limit))
