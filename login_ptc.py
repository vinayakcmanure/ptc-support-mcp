import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.async_api import async_playwright

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

profile_path = Path(os.getenv("PTC_PROFILE_DIR", ".ptc-browser-profile"))

if not profile_path.is_absolute():
    profile_path = BASE_DIR / profile_path

PROFILE = str(profile_path.resolve())


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch_persistent_context(
            PROFILE,
            headless=False,
        )

        page = browser.pages[0] if browser.pages else await browser.new_page()

        await page.goto(
            "https://www.ptc.com/en/support/",
            wait_until="domcontentloaded",
        )

        print(
            "Log in to PTC Support in the opened browser, "
            "then press Enter here."
        )

        # input() blocks, so run it off the event loop.
        await asyncio.to_thread(input)

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
