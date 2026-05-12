"""
Playwright Engine — Cross-platform website capture
Works on Windows, Linux, and Mac.

Captures:
- Screenshots of key pages
- Page text content
- Navigation structure
- CTA elements
- Form flows
"""

import asyncio
import base64
from pathlib import Path
from typing import Optional


class PlaywrightEngine:
    """
    Cross-platform website capture using Playwright.
    Navigates the startup website and captures everything Claude needs to audit it.
    """

    def __init__(self, url: str, headless: bool = True):
        self.url = url
        self.headless = headless
        self.screenshots = []
        self.pages_data = []

    async def capture(self) -> dict:
        """
        Navigate the website and capture all relevant data.

        Returns:
            dict with screenshots (base64), pages data, and metadata
        """
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise ImportError(
                "Playwright not installed. Run: pip install playwright && playwright install chromium"
            )

        screenshots = []
        pages = []

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context(
                viewport={"width": 1440, "height": 900},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = await context.new_page()

            try:
                # ── Page 1: Homepage ──────────────────────────────────────────
                print(f"    Capturing homepage: {self.url}")
                await page.goto(self.url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(2000)

                # Full page screenshot
                screenshot = await page.screenshot(full_page=True)
                screenshots.append({
                    "name": "homepage",
                    "data": base64.b64encode(screenshot).decode(),
                    "url": self.url
                })

                # Above-the-fold screenshot
                screenshot_atf = await page.screenshot(full_page=False)
                screenshots.append({
                    "name": "homepage_above_fold",
                    "data": base64.b64encode(screenshot_atf).decode(),
                    "url": self.url
                })

                # Extract page content
                homepage_data = await self._extract_page_data(page, "Homepage")
                pages.append(homepage_data)

                # ── Page 2: Look for pricing page ────────────────────────────
                pricing_url = await self._find_page_url(page, ["pricing", "plans", "price"])
                if pricing_url:
                    print(f"    Capturing pricing page: {pricing_url}")
                    await page.goto(pricing_url, wait_until="networkidle", timeout=20000)
                    await page.wait_for_timeout(1500)
                    screenshot = await page.screenshot(full_page=True)
                    screenshots.append({
                        "name": "pricing",
                        "data": base64.b64encode(screenshot).decode(),
                        "url": pricing_url
                    })
                    pages.append(await self._extract_page_data(page, "Pricing"))

                # ── Page 3: Look for about/product page ──────────────────────
                about_url = await self._find_page_url(page, ["about", "product", "how-it-works", "features"])
                if about_url and about_url != pricing_url:
                    print(f"    Capturing about/product page: {about_url}")
                    await page.goto(about_url, wait_until="networkidle", timeout=20000)
                    await page.wait_for_timeout(1500)
                    screenshot = await page.screenshot(full_page=True)
                    screenshots.append({
                        "name": "about_or_product",
                        "data": base64.b64encode(screenshot).decode(),
                        "url": about_url
                    })
                    pages.append(await self._extract_page_data(page, "About/Product"))

                # ── Back to homepage: Look for signup/CTA flow ───────────────
                await page.goto(self.url, wait_until="networkidle", timeout=20000)
                await page.wait_for_timeout(1000)

                # Find and click the primary CTA
                cta_clicked = await self._click_primary_cta(page)
                if cta_clicked:
                    await page.wait_for_timeout(2000)
                    screenshot = await page.screenshot(full_page=True)
                    screenshots.append({
                        "name": "after_cta_click",
                        "data": base64.b64encode(screenshot).decode(),
                        "url": page.url
                    })
                    pages.append(await self._extract_page_data(page, "After CTA Click"))
                    print(f"    Captured CTA flow: {page.url}")

            except Exception as e:
                print(f"    Warning: {e}")
            finally:
                await browser.close()

        return {
            "url": self.url,
            "screenshots": screenshots,
            "pages": pages,
            "engine": "playwright",
            "screenshot_count": len(screenshots)
        }

    async def _extract_page_data(self, page, page_name: str) -> dict:
        """Extract structured data from the current page."""
        try:
            data = await page.evaluate("""
                () => {
                    // Get all text content
                    const bodyText = document.body?.innerText?.slice(0, 5000) || '';

                    // Get headline/h1
                    const h1 = document.querySelector('h1')?.innerText || '';
                    const h2s = [...document.querySelectorAll('h2')].map(h => h.innerText).slice(0, 5);

                    // Get all CTAs (buttons and links that look like CTAs)
                    const buttons = [...document.querySelectorAll('button, a')].filter(el => {
                        const text = el.innerText?.trim();
                        return text && text.length < 50 && text.length > 1;
                    }).map(el => ({
                        text: el.innerText?.trim(),
                        tag: el.tagName,
                        href: el.href || null
                    })).slice(0, 20);

                    // Get navigation items
                    const navItems = [...document.querySelectorAll('nav a, header a')].map(a => ({
                        text: a.innerText?.trim(),
                        href: a.href
                    })).filter(a => a.text).slice(0, 15);

                    // Get forms
                    const forms = [...document.querySelectorAll('form')].map(form => ({
                        inputs: [...form.querySelectorAll('input, textarea, select')].map(i => ({
                            type: i.type || i.tagName,
                            placeholder: i.placeholder,
                            label: i.labels?.[0]?.innerText
                        }))
                    }));

                    // Get meta description
                    const metaDesc = document.querySelector('meta[name="description"]')?.content || '';

                    return {
                        title: document.title,
                        url: window.location.href,
                        h1,
                        h2s,
                        buttons,
                        navItems,
                        forms,
                        metaDesc,
                        bodyText: bodyText.replace(/\\s+/g, ' ').trim()
                    };
                }
            """)
            data["page_name"] = page_name
            return data
        except Exception:
            return {
                "page_name": page_name,
                "url": page.url,
                "title": "",
                "h1": "",
                "bodyText": ""
            }

    async def _find_page_url(self, page, keywords: list) -> Optional[str]:
        """Find a page URL matching any of the given keywords."""
        try:
            links = await page.evaluate("""
                (keywords) => {
                    return [...document.querySelectorAll('a[href]')]
                        .map(a => ({ text: a.innerText?.toLowerCase(), href: a.href }))
                        .filter(a => keywords.some(k => a.href.toLowerCase().includes(k) || a.text?.includes(k)))
                        .map(a => a.href);
                }
            """, keywords)
            return links[0] if links else None
        except Exception:
            return None

    async def _click_primary_cta(self, page) -> bool:
        """Find and click the primary CTA button."""
        cta_texts = [
            "get started", "start free", "try free", "sign up", "get started free",
            "start for free", "try it free", "create account", "get access",
            "request demo", "book demo", "schedule demo", "get a demo"
        ]
        try:
            for cta_text in cta_texts:
                button = page.get_by_text(cta_text, exact=False).first
                if await button.count() > 0:
                    await button.click()
                    return True
        except Exception:
            pass
        return False
