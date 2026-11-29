# Contributing

Thanks for your interest. This is a small community project; focused,
well-explained pull requests are welcome.

## Hard rules

- **No credentials**: no passwords, cookies, tokens, API keys or `.env` files.
- **No browser profiles**: never commit `.ptc-browser-profile/` or any
  Chromium/Playwright state.
- **No proprietary PTC content**: do not add full or partial PTC Technical
  Support article text to code, tests, fixtures, docs or screenshots.
- **Sanitized examples only**: use synthetic data and placeholders such as
  `CS123456`. Remove company, customer, host, user and path information from
  logs and stack traces.
- Do not add anything intended to bypass authentication or access controls.

## Development setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
python -m unittest discover -s tests -v
```

Tests are offline and must stay that way: no browser launch, no network, no
PTC account.

## Pull requests

1. Keep each PR focused on one change.
2. Use the asynchronous Playwright API only (`playwright.async_api`).
3. Update `README.md` and `CHANGELOG.md` when behavior changes.
4. Run `python -m py_compile server.py login_ptc.py` and the tests.
5. Check `git status` before committing to confirm no ignored/sensitive file
   is staged.
