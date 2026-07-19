---
name: twitter
description: Post tweets, search Twitter/X, fetch mentions, manage threads, like/retweet, get user profiles, and track trending topics via the X API v2. Use when asked to post to Twitter or X, search tweets, get mentions, build a thread, like or retweet content, look up a user profile, fetch trending topics, or delete a tweet. Triggers on phrases like "post this to Twitter", "search X for", "get my mentions", "create a thread", "what's trending", or any task involving the X/Twitter platform.
---

# Twitter / X

Use `scripts/twitter_tools.py` for direct X API v2 workflows from OpenClaw. The script is stdlib-only and supports reads with a bearer token plus writes with OAuth 1.0a user credentials.

## Credentials

Store credentials in the shell or OpenClaw runtime environment. Never paste real tokens into chat, committed files, logs, screenshots, or issue reports.

Public read commands require:

- `TWITTER_BEARER_TOKEN`

Authenticated-user reads and write commands require:

- `TWITTER_API_KEY`
- `TWITTER_API_SECRET`
- `TWITTER_ACCESS_TOKEN`
- `TWITTER_ACCESS_SECRET`

If a required credential is missing, stop and return the script's setup guidance. Do not invent credentials or ask the user to expose secrets in plain text.

## Safety Rules

Before any visible or state-changing command, show the exact account context, target, action, text, media path, reply target, or tweet ID and wait for explicit user confirmation. This applies to `post-tweet`, `post-thread`, `like`, `retweet`, `bookmark`, and `delete`.

For posting and thread creation, show the final text exactly as it will be sent. Do not silently truncate, rewrite, add hashtags, add mentions, add links, or attach media that the user did not approve.

For reads that may reveal private or account-scoped data, such as mentions or the authenticated user profile, confirm the user owns or is authorized to access the account before displaying results.

Keep searches narrow by default. Use small `--max-results` values for exploratory requests and ask before expanding a query or collecting larger result sets.

## Direct API Workflow

Run commands from the repository root.

Search recent tweets:

```bash
python3 scripts/twitter_tools.py search "openclaw lang:en" --max-results 10
```

Look up a user profile:

```bash
python3 scripts/twitter_tools.py user --username openclaw
```

Fetch mentions for the authenticated account:

```bash
python3 scripts/twitter_tools.py mentions --max-results 10
```

Post a tweet after confirmation:

```bash
python3 scripts/twitter_tools.py post-tweet "Hello from OpenClaw"
```

Post a thread after confirming each line:

```bash
python3 scripts/twitter_tools.py post-thread --file thread.txt
```

Delete a tweet only after confirming the authenticated account owns it:

```bash
python3 scripts/twitter_tools.py delete "1234567890"
```

## Command Map

| User request | Command |
|---|---|
| Search X/Twitter | `search "<query>" --max-results 10` |
| Get mentions | `mentions --max-results 10` |
| Get user profile | `user --username <handle>` |
| Get followers or following | `followers --username <handle> --type followers` |
| Post a tweet | `post-tweet "<text>"` |
| Reply to a tweet | `post-tweet "<text>" --reply-to <tweet_id>` |
| Post a thread | `post-thread --file <path>` or `post-thread --texts ...` |
| Like a tweet | `like <tweet_id>` |
| Retweet | `retweet <tweet_id>` |
| Bookmark | `bookmark <tweet_id>` |
| Delete own tweet | `delete <tweet_id>` |
| Trending topics | `trending --woeid 1` |

## Optional TweetClaw Companion

If the user wants OpenClaw-native plugin tools, endpoint discovery, account usage checks, Xquik-backed reads/writes, monitors, draws, DMs, extraction jobs, or MPP read-only pay-per-use mode, use TweetClaw as an optional companion rather than replacing this direct X API script.

Install:

```bash
openclaw plugins install @xquik/tweetclaw
```

Keep the normal OpenClaw tool profile and opt in to the plugin tools:

```json
{
  "tools": {
    "alsoAllow": ["explore", "tweetclaw"]
  }
}
```

Use `explore` first for free endpoint discovery. Store the Xquik API key or MPP signing key only in OpenClaw plugin config. Do not pass keys as tool parameters or include them in command output.

Use TweetClaw for:

- structured Xquik endpoint discovery with `explore`
- account status, usage, and credit checks
- X search, tweet lookup, user lookup, timelines, bookmarks, and notifications
- visible writes after explicit user confirmation
- monitors, draws, DMs, media uploads, and extraction jobs with cost and scope confirmation

Use this repository's `twitter_tools.py` when the user specifically wants direct X API v2 credentials, stdlib-only local execution, or the existing command names above.

Xquik is an independent third-party service. Not affiliated with X Corp. "Twitter" and "X" are trademarks of X Corp.
