---
name: hn
description: Fetch trending stories from Hacker News front page via SOCKS5 proxy. Extract headlines (translated to Chinese), then rank by points. Default user output: 20 stories, no URLs, no points/comments counts, headlines in Chinese. Use when users ask "What's trending on Hacker News?", "Show me top HN stories", or request HN content. The skill uses a SOCKS5 proxy at 127.0.0.1 port 7891 for network access.
---

# Hacker News

Fetch trending stories from Hacker News with automatic point ranking.

## Quick Start

Use the provided script to fetch HN front page stories ranked by points:

```bash
# Default: fetch 20 stories
python3 scripts/fetch_hn.py --limit=20

# Fetch item details by ID
python3 scripts/fetch_hn.py --item=46857488

# Show help
python3 scripts/fetch_hn.py --help
```

Output format (raw script output):
```
1. [342 pts, 89 comments]
   Headline text goes here
   https://example.com/article
```

Note: URLs should NOT be included in user-facing output. Only show:
- Rank number
- Headline text (translated to Chinese)

User-facing output should NOT include points and comments counts by default.

Use the script with --limit to control the number of stories, then filter out the URL lines and points/comments counts, and translate headlines to Chinese before sending.

## Requirements

**Dependencies:**
```bash
pip3 install beautifulsoup4 requests pysocks
```

**Prerequisites:**
- SOCKS5 proxy running (default: 127.0.0.1:7891)
- Network access to news.ycombinator.com through the proxy

## Default User Output

**Default behavior for user-facing messages:**
- Show **20 stories** by default
- **No URLs** - removed for cleaner display
- **No points/comments counts** - removed for cleaner display
- Headlines **translated to Chinese**
- Only display:
  - Rank number
  - Translated headline text

Use the script with `--limit=20` (or custom number) to fetch stories, then:
1. Filter out the URL lines
2. Filter out points/comments counts
3. Translate headlines to Chinese
4. Send to user

## Fetching Item Details

To fetch detailed information and comments for a specific HN item:

```bash
# Get item details with comments
python3 scripts/fetch_hn.py --item=46857488
```

Output includes:
- Title and original URL
- Points and comments count
- Author and post time
- Full comment thread (with proper nesting indentation)

Item IDs can be found by fetching the front page (they're included in the URL output).

**Default user-facing behavior for details:**
- Translate title and comments to Chinese if needed
- Show author, time, points, and comments
- Display full comment thread with indentation

Example output (what users should see):
```
1. 击败40年历史的加密狗保护机制
```

## Configuration

**Proxy Settings:**
Default proxy is `127.0.0.1:7891`. To change it, edit these lines in `fetch_hn.py`:
```python
PROXY_HOST = "127.0.0.1"
PROXY_PORT = 7891
```

**Skip Proxy (testing only):**
Use the `HNSKIPPROXY` environment variable if you have direct network access:
```bash
HNSKIPPROXY=1 python3 scripts/fetch_hn.py
```

Note: Skipping proxy requires the `requests` library.

## Script Details

**fetch_hn.py**

Fetches Hacker News front page via SOCKS5 proxy and extracts:
- Story titles
- Article/URL links
- Point counts
- Comment counts

Also supports fetching detailed information for specific items including:
- Full comment threads
- Author and timestamp
- Nested comment structure

The script automatically:
- Sorts stories by points (highest first)
- Shows all available stories (use --limit to control)
- Formats output with clear hierarchy

**Post-processing required:**
- Translate headlines to Chinese
- Remove URL lines from user-facing output
- Remove points/comments counts from user-facing output
- Keep rank and translated headlines only

**Usage:**
```bash
# Default: 20 stories
python3 scripts/fetch_hn.py --limit=20

# Fetch specific item details
python3 scripts/fetch_hn.py --item=46857488

# Skip proxy for testing (if you have direct access)
HNSKIPPROXY=1 python3 scripts/fetch_hn.py --limit=20

# Show help
python3 scripts/fetch_hn.py --help
```

**Output Control:**
- Use `--limit` flag to control the number of stories (default recommendation: 20 for user output)
- Use `--item=ID` to fetch detailed information and comments for a specific story

**Item IDs:**
Item IDs are extracted from HN URLs like:
- `https://news.ycombinator.com/item?id=46857488` → ID is `46857488`

## Resources

### scripts/

**fetch_hn.py** - Main script that:
1. Connects to Hacker News via SOCKS5 proxy
2. Parses HTML to extract story data
3. Ranks by points
4. Formats and outputs results

Note: Script outputs raw data including URLs. **Default User Output:**
- Fetch 20 stories (or custom number via --limit)
- Translate English headlines to Chinese
- Remove URL lines
- Remove points/comments counts
- Display only: rank and translated headline
