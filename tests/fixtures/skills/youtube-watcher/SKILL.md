---
name: youtube-watcher
description: Watch YouTube URLs via CLI scripts and report download errors.
---

# YouTube Watcher

## Requirements

- Provide a CLI command that accepts a YouTube URL argument
- Download or fetch video metadata and write JSON output to stdout
- Exit non-zero and print stderr when the URL is invalid
- Handle network HTTP errors from the download script

## Capabilities

- Parse command-line flags for output path
- Run the fetch script against a remote API endpoint
