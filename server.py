import os
import re
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from bs4 import BeautifulSoup
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from playwright.async_api import (
    async_playwright,
    TimeoutError as PlaywrightTimeoutError,
)

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

mcp = FastMCP("ptc-support")

profile_setting = os.getenv(
    "PTC_PROFILE_DIR",
    ".ptc-browser-profile",
)

profile_path = Path(profile_setting)

if not profile_path.is_absolute():
    profile_path = BASE_DIR / profile_path

PROFILE = str(profile_path.resolve())

HEADLESS = os.getenv(
    "PTC_HEADLESS",
    "true",
).lower() == "true"

# The PTC Knowledgebase Search page is a Coveo Atomic UI. There is no
# keyword query-string endpoint (the old /search-results?keyword= URL 404s).
# A search is driven through the page's search box; the page then exposes
# the query as a "#q=<text>" hash, which is used only as a fallback.
# (The legacy PTC_SEARCH_URL variable is intentionally ignored.)
SEARCH_PAGE_URL = os.getenv(
    "PTC_SEARCH_PAGE_URL",
    "https://www.ptc.com/en/support/search",
)

ARTICLE_BASE_URL = "https://www.ptc.com/en/support/article/"

TIMEOUT = int(
    os.getenv(
        "PTC_TIMEOUT_MS",
        "45000",
    )
)

ARTICLE_RE = re.compile(
    r"/support/article/(CS\d+)",
    re.I,
)

TITLE_PREFIX_RE = re.compile(
    r"^\s*(CS\d+)\s*[-–:]\s*",
    re.I,
)

# Walks the document and every open shadow root (Coveo renders result
# links inside shadow DOM) and returns [text, href] for article links.
COLLECT_LINKS_JS = """
() => {
  const out = [];
  const walk = (root) => {
    root.querySelectorAll('a').forEach((a) => {
      if (/\\/support\\/article\\/CS\\d+/i.test(a.href)) {
        out.push([(a.textContent || '').trim(), a.href]);
      }
    });
    root.querySelectorAll('*').forEach((e) => {
      if (e.shadowRoot) walk(e.shadowRoot);
    });
  };
  walk(document);
  return out;
}
"""

SEARCH_BOX_SELECTOR = (
    "atomic-search-box input, atomic-search-box textarea"
)


async def _context():
    playwright = await async_playwright().start()

    browser = await playwright.chromium.launch_persistent_context(
        PROFILE,
        headless=HEADLESS,
        viewport={
            "width": 1440,
            "height": 1000,
        },
    )

    return playwright, browser


def _clean_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(
        [
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "noscript",
        ]
    ):
        tag.decompose()

    main = (
        soup.select_one("main")
        or soup.select_one("article")
        or soup.body
        or soup
    )

    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in main.get_text("\n").splitlines()
    ]

    return "\n".join(
        line for line in lines if line
    )


SECTION_HEADINGS = (
    "Applies To",
    "Description",
    "Cause",
    "Resolution",
    "Solution",
    "Workaround",
)

SECTION_END_HEADINGS = (
    "Related",
    "Others also liked..",
    "Knowledgebase Search",
)


def _extract_sections(text: str, title: str) -> dict:
    """Split cleaned article text into its named sections."""

    lines = text.splitlines()

    # Start after the article title so site navigation is skipped.
    start = 0

    if title:
        for index, line in enumerate(lines):
            if line.strip() == title:
                start = index + 1
                break

    sections = {}
    current = None

    for line in lines[start:]:
        stripped = line.strip()

        if stripped in SECTION_END_HEADINGS:
            break

        if stripped in SECTION_HEADINGS:
            current = stripped
            sections.setdefault(current, [])
            continue

        if current:
            sections[current].append(line)

    return {
        name: "\n".join(body).strip()
        for name, body in sections.items()
    }


def _looks_like_login(url: str) -> bool:
    lowered = url.lower()

    return any(
        term in lowered
        for term in (
            "/login",
            "signin",
            "sign-in",
            "oidc",
            "okta",
            "login.ptc.com",
        )
    )


async def _wait_for_results(page, timeout_s: float = 20.0) -> list:
    """Poll until article links render (or the UI reports no results)."""

    waited = 0.0
    links: list = []

    while waited < timeout_s:
        await page.wait_for_timeout(500)
        waited += 0.5

        links = await page.evaluate(COLLECT_LINKS_JS)

        if links:
            # Let the result list finish rendering, then re-read once.
            await page.wait_for_timeout(1000)
            return await page.evaluate(COLLECT_LINKS_JS)

        if waited >= 4.0 and await page.locator(
            "atomic-no-results"
        ).count():
            break

    return links


def _dedupe_results(raw_links: list, max_results: int) -> list:
    results = []
    seen = set()

    for text, href in raw_links:
        match = ARTICLE_RE.search(href or "")

        if not match:
            continue

        cs_number = match.group(1).upper()

        if cs_number in seen:
            continue

        seen.add(cs_number)

        title = re.sub(r"\s+", " ", text or "").strip()
        title = TITLE_PREFIX_RE.sub("", title).strip()

        results.append(
            {
                "article": cs_number,
                "title": title or cs_number,
                "url": f"{ARTICLE_BASE_URL}{cs_number}",
            }
        )

        if len(results) >= max_results:
            break

    return results


@mcp.tool()
async def search_ptc_kb(
    query: str,
    max_results: int = 10,
) -> dict:
    """
    Search PTC Technical Support and return relevant
    CS article IDs, titles and URLs.
    """

    query = query.strip()

    if not query:
        return {
            "error": "query must not be empty",
        }

    max_results = max(
        1,
        min(max_results, 25),
    )

    playwright = None
    browser = None

    try:
        playwright, browser = await _context()

        pages = browser.pages

        if pages:
            page = pages[0]
        else:
            page = await browser.new_page()

        diagnostics = {
            "search_page_url": SEARCH_PAGE_URL,
            "mode": None,
            "search_ui_found": False,
        }

        await page.goto(
            SEARCH_PAGE_URL,
            wait_until="domcontentloaded",
            timeout=TIMEOUT,
        )

        diagnostics["landed_url"] = page.url
        diagnostics["page_title"] = await page.title()
        diagnostics["auth_redirected"] = _looks_like_login(
            page.url
        )

        if diagnostics["auth_redirected"]:
            return {
                "query": query,
                "results": [],
                "note": (
                    "PTC redirected to a login page. Run "
                    "login_ptc.py to refresh .ptc-browser-profile."
                ),
                "diagnostics": diagnostics,
            }

        # Primary path: use the real search box.
        raw_links = []

        try:
            box = page.locator(SEARCH_BOX_SELECTOR).first

            await box.wait_for(
                state="visible",
                timeout=20000,
            )

            diagnostics["search_ui_found"] = True
            diagnostics["mode"] = "search-box"

            await box.click()
            await box.fill(query)
            await box.press("Enter")

            raw_links = await _wait_for_results(page)

        except PlaywrightTimeoutError:
            diagnostics["search_ui_found"] = False

        # Fallback: Coveo hash state (#q=...) on the same page.
        if not raw_links:
            diagnostics["mode"] = (
                (diagnostics["mode"] or "") + "+hash-fallback"
            ).lstrip("+")

            await page.goto(
                f"{SEARCH_PAGE_URL}#q={quote(query)}",
                wait_until="domcontentloaded",
                timeout=TIMEOUT,
            )

            raw_links = await _wait_for_results(page)

        diagnostics["final_url"] = page.url
        diagnostics["final_title"] = await page.title()
        diagnostics["candidate_links"] = len(raw_links)

        results = _dedupe_results(raw_links, max_results)

        if not results:
            return {
                "query": query,
                "results": [],
                "note": (
                    "No CS article links were detected. The search "
                    "may have returned no hits, or the PTC page "
                    "structure changed."
                ),
                "diagnostics": diagnostics,
            }

        return {
            "query": query,
            "results": results,
        }

    except PlaywrightTimeoutError:
        return {
            "error": "PTC search page timed out",
            "query": query,
        }

    except Exception as error:
        return {
            "error": str(error),
            "error_type": type(error).__name__,
            "query": query,
        }

    finally:
        if browser is not None:
            await browser.close()

        if playwright is not None:
            await playwright.stop()


@mcp.tool()
async def get_ptc_article(
    article_id: str,
    max_chars: int = 30000,
) -> dict:
    """
    Retrieve a PTC Technical Support article,
    for example CS476171, using the saved PTC login.
    """

    match = re.fullmatch(
        r"CS?\s*(\d+)",
        article_id.strip(),
        re.I,
    )

    if not match:
        return {
            "error": (
                "article_id must look like CS476171"
            ),
        }

    cs_number = "CS" + match.group(1)

    max_chars = max(
        2000,
        min(max_chars, 100000),
    )

    requested_url = f"{ARTICLE_BASE_URL}{cs_number}"

    playwright = None
    browser = None

    try:
        playwright, browser = await _context()

        pages = browser.pages

        if pages:
            page = pages[0]
        else:
            page = await browser.new_page()

        await page.goto(
            requested_url,
            wait_until="domcontentloaded",
            timeout=TIMEOUT,
        )

        await page.wait_for_timeout(1500)

        # innerText keeps inline markup (code, links) on one line;
        # fall back to the BeautifulSoup cleaner if <main> is absent.
        main_locator = page.locator("main").first

        if await main_locator.count():
            raw_text = await main_locator.inner_text()

            text = "\n".join(
                line
                for line in (
                    re.sub(r"[ \t]+", " ", row).strip()
                    for row in raw_text.splitlines()
                )
                if line
            )
        else:
            text = _clean_text(await page.content())

        login_detected = _looks_like_login(page.url)

        h1 = page.locator("main h1").first

        if await h1.count():
            title = re.sub(
                r"\s+", " ", await h1.inner_text()
            ).strip()
        else:
            title = ""

        if not title:
            title = re.sub(
                r"^Article\s*-\s*" + cs_number + r"\s*-\s*",
                "",
                await page.title(),
            )

        sections = _extract_sections(text, title)

        return {
            "article": cs_number,
            "url": f"{ARTICLE_BASE_URL}{cs_number}",
            "title": title,
            "login_required": login_detected,
            "applies_to": sections.get("Applies To", ""),
            "description": sections.get("Description", ""),
            "cause": sections.get("Cause", ""),
            "resolution": (
                sections.get("Resolution")
                or sections.get("Solution", "")
            ),
            "content": text[:max_chars],
            "truncated": len(text) > max_chars,
        }

    except PlaywrightTimeoutError:
        return {
            "error": "PTC article page timed out",
            "article": cs_number,
            "url": requested_url,
        }

    except Exception as error:
        return {
            "error": str(error),
            "error_type": type(error).__name__,
            "article": cs_number,
            "url": requested_url,
        }

    finally:
        if browser is not None:
            await browser.close()

        if playwright is not None:
            await playwright.stop()


@mcp.tool()
async def diagnose_windchill_error(
    error_text: str,
    windchill_version: Optional[str] = None,
    max_results: int = 10,
) -> dict:
    """
    Search PTC Technical Support using a Windchill
    exception, stack trace or log fragment.
    """

    compact_text = re.sub(
        r"\s+",
        " ",
        error_text,
    ).strip()

    if not compact_text:
        return {
            "error": "error_text must not be empty",
        }

    # Exception class names, e.g. wt.pds.AdvancedQueryAccessException
    exceptions = re.findall(
        (
            r"(?:[a-zA-Z_$][\w$]*\.)+"
            r"[A-Z][\w$]*(?:Exception|Error)"
        ),
        compact_text,
    )

    generic = {
        "Exception",
        "RuntimeException",
        "Throwable",
        "Error",
        "WTException",
        "InvocationTargetException",
    }

    short_names = []

    for name in exceptions:
        short = name.rsplit(".", 1)[-1]

        if short not in generic and short not in short_names:
            short_names.append(short)

    # Message text following the first exception, if any.
    message = ""

    if exceptions:
        after = compact_text.split(exceptions[0], 1)[-1]
        after = after.lstrip(" :-")
        # stop at the first stack frame
        after = re.split(r"\s+at\s+[\w$.]+\(", after)[0]
        message = after[:120].strip()

    version = windchill_version or ""

    queries = []

    if short_names:
        primary = short_names[0]

        if message:
            queries.append(
                f"Windchill {version} {primary} {message}"
            )

        queries.append(f"Windchill {version} {primary}")
        queries.append(f"Windchill {primary}")
    else:
        queries.append(
            f"Windchill {version} {compact_text[:200]}"
        )
        queries.append(f"Windchill {compact_text[:80]}")

    tried = []
    last = {}

    for query in queries:
        query = re.sub(r"\s+", " ", query).strip()

        if query in tried:
            continue

        tried.append(query)

        last = await search_ptc_kb(
            query=query,
            max_results=max_results,
        )

        if last.get("results"):
            break

    last["queries_tried"] = tried

    return last


if __name__ == "__main__":
    mcp.run(transport="stdio")