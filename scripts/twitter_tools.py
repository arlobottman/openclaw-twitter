#!/usr/bin/env python3
"""
twitter_tools.py — X/Twitter API v2 integration for OpenClaw.
Stdlib only. No external dependencies.

Auth:
  Read ops  → TWITTER_BEARER_TOKEN
  Write ops → TWITTER_API_KEY, TWITTER_API_SECRET,
               TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET

Usage: python3 twitter_tools.py <command> [options]
Run with --help for per-command help.
"""

import sys
import os
import json
import time
import hmac
import hashlib
import base64
import urllib.request
import urllib.parse
import urllib.error
import argparse
import secrets
import email.utils

# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

def _bearer_headers():
    token = os.environ.get("TWITTER_BEARER_TOKEN")
    if not token:
        raise EnvironmentError("TWITTER_BEARER_TOKEN not set")
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def _oauth1_headers(method: str, url: str, params: dict | None = None):
    """Build OAuth 1.0a Authorization header for write operations."""
    api_key        = os.environ.get("TWITTER_API_KEY")
    api_secret     = os.environ.get("TWITTER_API_SECRET")
    access_token   = os.environ.get("TWITTER_ACCESS_TOKEN")
    access_secret  = os.environ.get("TWITTER_ACCESS_SECRET")
    for name, val in [
        ("TWITTER_API_KEY", api_key),
        ("TWITTER_API_SECRET", api_secret),
        ("TWITTER_ACCESS_TOKEN", access_token),
        ("TWITTER_ACCESS_SECRET", access_secret),
    ]:
        if not val:
            raise EnvironmentError(f"{name} not set")

    nonce     = secrets.token_hex(16)
    timestamp = str(int(time.time()))

    oauth_params = {
        "oauth_consumer_key":     api_key,
        "oauth_nonce":            nonce,
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp":        timestamp,
        "oauth_token":            access_token,
        "oauth_version":          "1.0",
    }

    all_params = {**oauth_params, **(params or {})}
    sorted_params = "&".join(
        f"{urllib.parse.quote(k, safe='')}"
        f"={urllib.parse.quote(str(v), safe='')}"
        for k, v in sorted(all_params.items())
    )

    base_string = "&".join([
        method.upper(),
        urllib.parse.quote(url, safe=""),
        urllib.parse.quote(sorted_params, safe=""),
    ])

    signing_key = (
        urllib.parse.quote(api_secret, safe="")
        + "&"
        + urllib.parse.quote(access_secret, safe="")
    )

    sig = hmac.new(
        signing_key.encode(), base_string.encode(), hashlib.sha1
    ).digest()
    oauth_params["oauth_signature"] = base64.b64encode(sig).decode()

    auth_header = "OAuth " + ", ".join(
        f'{urllib.parse.quote(k, safe="")}="{urllib.parse.quote(str(v), safe="")}"'
        for k, v in sorted(oauth_params.items())
    )

    return {
        "Authorization": auth_header,
        "Content-Type":  "application/json",
    }


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

BASE = "https://api.twitter.com/2"


def _get(path: str, params: dict | None = None, auth: str = "bearer") -> dict:
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = _bearer_headers() if auth == "bearer" else _oauth1_headers("GET", BASE + path, params)
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        raise RuntimeError(f"HTTP {e.code}: {body}") from e


def _post(path: str, body: dict, params: dict | None = None) -> dict:
    url = BASE + path
    headers = _oauth1_headers("POST", BASE + path, params)
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body_txt = e.read().decode()
        raise RuntimeError(f"HTTP {e.code}: {body_txt}") from e


def _delete(path: str) -> dict:
    url = BASE + path
    headers = _oauth1_headers("DELETE", BASE + path)
    req = urllib.request.Request(url, headers=headers, method="DELETE")
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        raise RuntimeError(f"HTTP {e.code}: {body}") from e


def _upload_media(image_path: str) -> str:
    """Upload media via v1.1 endpoint (still required for media uploads). Returns media_id_string."""
    api_key      = os.environ.get("TWITTER_API_KEY")
    api_secret   = os.environ.get("TWITTER_API_SECRET")
    access_token = os.environ.get("TWITTER_ACCESS_TOKEN")
    access_secret= os.environ.get("TWITTER_ACCESS_SECRET")

    upload_url = "https://upload.twitter.com/1.1/media/upload.json"

    with open(image_path, "rb") as f:
        media_data = base64.b64encode(f.read()).decode()

    # Build multipart form manually
    boundary = secrets.token_hex(16)
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="media_data"\r\n\r\n'
        f"{media_data}\r\n"
        f"--{boundary}--\r\n"
    ).encode()

    # OAuth for v1.1
    nonce     = secrets.token_hex(16)
    timestamp = str(int(time.time()))
    oauth_params = {
        "oauth_consumer_key":     api_key,
        "oauth_nonce":            nonce,
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp":        timestamp,
        "oauth_token":            access_token,
        "oauth_version":          "1.0",
    }
    sorted_params = "&".join(
        f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(str(v), safe='')}"
        for k, v in sorted(oauth_params.items())
    )
    base_string = "&".join([
        "POST",
        urllib.parse.quote(upload_url, safe=""),
        urllib.parse.quote(sorted_params, safe=""),
    ])
    signing_key = (
        urllib.parse.quote(api_secret, safe="")
        + "&"
        + urllib.parse.quote(access_secret, safe="")
    )
    sig = hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha1).digest()
    oauth_params["oauth_signature"] = base64.b64encode(sig).decode()

    auth_header = "OAuth " + ", ".join(
        f'{urllib.parse.quote(k, safe="")}={urllib.parse.quote(str(v), safe="")}'
        for k, v in sorted(oauth_params.items())
    )

    req = urllib.request.Request(
        upload_url,
        data=body,
        headers={
            "Authorization": auth_header,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())
            return result["media_id_string"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Media upload HTTP {e.code}: {e.read().decode()}") from e


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_post_tweet(args):
    """Post a single tweet, optionally with media."""
    body: dict = {"text": args.text}
    if args.media:
        media_id = _upload_media(args.media)
        body["media"] = {"media_ids": [media_id]}
    if args.reply_to:
        body["reply"] = {"in_reply_to_tweet_id": args.reply_to}
    result = _post("/tweets", body)
    print(json.dumps(result, indent=2))
    return result


def cmd_post_thread(args):
    """Post a thread from a newline-separated text file or --texts."""
    if args.file:
        with open(args.file) as f:
            texts = [line.strip() for line in f if line.strip()]
    else:
        texts = args.texts

    if not texts:
        raise ValueError("Provide --file or --texts")

    results = []
    reply_id = None
    for text in texts:
        body: dict = {"text": text}
        if reply_id:
            body["reply"] = {"in_reply_to_tweet_id": reply_id}
        result = _post("/tweets", body)
        reply_id = result.get("data", {}).get("id")
        results.append(result)
        time.sleep(0.5)  # brief pause between thread tweets

    print(json.dumps(results, indent=2))
    return results


def cmd_search(args):
    """Search recent tweets (last 7 days, free tier)."""
    params = {
        "query":       args.query,
        "max_results": args.max_results,
        "tweet.fields": "created_at,author_id,public_metrics",
    }
    if args.next_token:
        params["next_token"] = args.next_token
    result = _get("/tweets/search/recent", params)
    print(json.dumps(result, indent=2))
    return result


def cmd_mentions(args):
    """Fetch mentions for the authenticated user."""
    me = _get("/users/me", auth="bearer")
    user_id = me["data"]["id"]
    params = {
        "max_results":  args.max_results,
        "tweet.fields": "created_at,author_id,public_metrics",
    }
    result = _get(f"/users/{user_id}/mentions", params, auth="bearer")
    print(json.dumps(result, indent=2))
    return result


def cmd_user(args):
    """Get user profile info."""
    if args.username:
        params = {
            "usernames":   args.username,
            "user.fields": "description,public_metrics,created_at,location,url",
        }
        result = _get("/users/by", params)
    else:
        params = {"user.fields": "description,public_metrics,created_at,location"}
        result = _get("/users/me", params)
    print(json.dumps(result, indent=2))
    return result


def cmd_followers(args):
    """Get followers or following list for a user."""
    if args.username:
        lookup = _get("/users/by", {"usernames": args.username})
        user_id = lookup["data"][0]["id"]
    else:
        me = _get("/users/me")
        user_id = me["data"]["id"]

    endpoint = "followers" if args.type == "followers" else "following"
    params = {
        "max_results": args.max_results,
        "user.fields": "description,public_metrics",
    }
    result = _get(f"/users/{user_id}/{endpoint}", params)
    print(json.dumps(result, indent=2))
    return result


def cmd_like(args):
    """Like a tweet."""
    me = _get("/users/me")
    user_id = me["data"]["id"]
    result = _post(f"/users/{user_id}/likes", {"tweet_id": args.tweet_id})
    print(json.dumps(result, indent=2))
    return result


def cmd_retweet(args):
    """Retweet a tweet."""
    me = _get("/users/me")
    user_id = me["data"]["id"]
    result = _post(f"/users/{user_id}/retweets", {"tweet_id": args.tweet_id})
    print(json.dumps(result, indent=2))
    return result


def cmd_bookmark(args):
    """Bookmark a tweet."""
    me = _get("/users/me")
    user_id = me["data"]["id"]
    result = _post(f"/users/{user_id}/bookmarks", {"tweet_id": args.tweet_id})
    print(json.dumps(result, indent=2))
    return result


def cmd_delete(args):
    """Delete a tweet."""
    result = _delete(f"/tweets/{args.tweet_id}")
    print(json.dumps(result, indent=2))
    return result


def cmd_trending(args):
    """Fetch trending topics for a WOEID (default: worldwide=1)."""
    # Trending is still v1.1 only
    woeid     = args.woeid
    api_key   = os.environ.get("TWITTER_API_KEY")
    api_secret= os.environ.get("TWITTER_API_SECRET")
    at        = os.environ.get("TWITTER_ACCESS_TOKEN")
    ats       = os.environ.get("TWITTER_ACCESS_SECRET")

    trend_url = f"https://api.twitter.com/1.1/trends/place.json?id={woeid}"

    nonce     = secrets.token_hex(16)
    timestamp = str(int(time.time()))
    oauth_p   = {
        "oauth_consumer_key":     api_key,
        "oauth_nonce":            nonce,
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp":        timestamp,
        "oauth_token":            at,
        "oauth_version":          "1.0",
    }
    all_p = {**oauth_p, "id": str(woeid)}
    sorted_p = "&".join(
        f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(str(v), safe='')}"
        for k, v in sorted(all_p.items())
    )
    base = "&".join([
        "GET",
        urllib.parse.quote(f"https://api.twitter.com/1.1/trends/place.json", safe=""),
        urllib.parse.quote(sorted_p, safe=""),
    ])
    signing = urllib.parse.quote(api_secret, safe="") + "&" + urllib.parse.quote(ats, safe="")
    sig = hmac.new(signing.encode(), base.encode(), hashlib.sha1).digest()
    oauth_p["oauth_signature"] = base64.b64encode(sig).decode()

    auth_header = "OAuth " + ", ".join(
        f'{urllib.parse.quote(k, safe="")}="{urllib.parse.quote(str(v), safe="")}"'
        for k, v in sorted(oauth_p.items())
    )

    req = urllib.request.Request(trend_url, headers={"Authorization": auth_header})
    try:
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())
            print(json.dumps(result, indent=2))
            return result
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode()}") from e


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="X/Twitter API v2 tools for OpenClaw",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # post-tweet
    p = sub.add_parser("post-tweet", help="Post a single tweet")
    p.add_argument("text", help="Tweet text (max 280 chars)")
    p.add_argument("--media", help="Path to image/video file to attach")
    p.add_argument("--reply-to", help="Tweet ID to reply to")

    # post-thread
    p = sub.add_parser("post-thread", help="Post a thread of tweets")
    p.add_argument("--file", help="File with one tweet per line")
    p.add_argument("--texts", nargs="+", help="Tweet texts as arguments")

    # search
    p = sub.add_parser("search", help="Search recent tweets")
    p.add_argument("query", help="Search query (e.g. '#python lang:en')")
    p.add_argument("--max-results", type=int, default=10,
                   help="Results per page (10-100, default 10)")
    p.add_argument("--next-token", help="Pagination token")

    # mentions
    p = sub.add_parser("mentions", help="Fetch your mentions")
    p.add_argument("--max-results", type=int, default=10)

    # user
    p = sub.add_parser("user", help="Get user profile info")
    p.add_argument("--username", help="Username to look up (default: authenticated user)")

    # followers
    p = sub.add_parser("followers", help="Get followers or following list")
    p.add_argument("--username", help="Username (default: authenticated user)")
    p.add_argument("--type", choices=["followers", "following"], default="followers")
    p.add_argument("--max-results", type=int, default=100)

    # like
    p = sub.add_parser("like", help="Like a tweet")
    p.add_argument("tweet_id", help="Tweet ID to like")

    # retweet
    p = sub.add_parser("retweet", help="Retweet a tweet")
    p.add_argument("tweet_id", help="Tweet ID to retweet")

    # bookmark
    p = sub.add_parser("bookmark", help="Bookmark a tweet")
    p.add_argument("tweet_id", help="Tweet ID to bookmark")

    # delete
    p = sub.add_parser("delete", help="Delete one of your tweets")
    p.add_argument("tweet_id", help="Tweet ID to delete")

    # trending
    p = sub.add_parser("trending", help="Fetch trending topics")
    p.add_argument("--woeid", type=int, default=1,
                   help="Where On Earth ID (default 1 = worldwide)")

    args = parser.parse_args()

    commands = {
        "post-tweet":  cmd_post_tweet,
        "post-thread": cmd_post_thread,
        "search":      cmd_search,
        "mentions":    cmd_mentions,
        "user":        cmd_user,
        "followers":   cmd_followers,
        "like":        cmd_like,
        "retweet":     cmd_retweet,
        "bookmark":    cmd_bookmark,
        "delete":      cmd_delete,
        "trending":    cmd_trending,
    }

    try:
        commands[args.command](args)
    except (EnvironmentError, RuntimeError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
