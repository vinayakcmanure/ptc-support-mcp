# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added
- Local MCP server (`server.py`) exposing `search_ptc_kb`, `get_ptc_article`
  and `diagnose_windchill_error`.
- `login_ptc.py` for one-time interactive sign-in into a local persistent
  browser profile.
- Offline unit tests that use only synthetic data.
- Public documentation: `README.md`, `SECURITY.md`, `CONTRIBUTING.md`.

### Fixed
- `requirements.txt` now pins `mcp<2`. The server imports
  `mcp.server.fastmcp`, which does not exist in mcp 2.x, so a fresh install
  previously failed at import time.
