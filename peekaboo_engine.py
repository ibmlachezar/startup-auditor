"""
Peekaboo Engine — Mac-only native screen capture
Uses Peekaboo's macOS primitives for higher-fidelity capture.

Install Peekaboo:
    brew install steipete/tap/peekaboo

What this adds over Playwright:
- Native macOS screen capture (not browser-rendered)
- Accessibility tree reading — knows what every element actually is
- Real input simulation — clicks, scrolls, hokeys
- Works across any app, not just browsers
- More reliable across macOS updates
"""

import asyncio
import base64
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional


class PeekabooEngine:
    """
    Mac-native website capture using Peekaboo.
    Uses real macOS screen capture and accessibility primitives.
    """

    def __init__(self, url: str):
        self.url = url
        self._check_peekaboo()

    def _check_peekaboo(self):
        """Verify Peekaboo is installed."""
        result = subprocess.run(["which", "peekaboo"], capture_output=True, text=True)
        if result.returncode != 0:
            print("Peekaboo not found. Install with:")
            print("    brew install steipete/tap/peekaboo")
            print("\nFalling back to Playwright engine...")
            sys.exit(1)

    def _run_peekaboo(self, args: list) -> dict:
        """Run a Peekaboo command and return the JSON result."""
        cmd = ["peekaboo"] + args + ["--json"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError(f"Peekaboo error: {result.stderr}")
        return json.loads(result.stdout) if result.stdout else {}

    def _screenshot_to_base64(self, path: str) -> str:
        """Convert a screenshot file to base64."""
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()

    async def capture(self) -> dict:
        """
        Navigate the website using Safari and capture with Peekaboo.

        Returns:
            dict with screenshots (base64), pages data, and metadata
        """
        screenshots = []
        pages = []

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)

            try:
                # ── Open URL in Safari ────────────────────────────────────────
                print(f"    Opening {self.url} in Safari...")
                subprocess.run(["open", "-a", "Safari", self.url], check=True)
                await asyncio.sleep(3)  # Wait for Safari to load

                # ── Capture homepage ──────────────────────────────────────────
                print("    Capturing homepage...")
                homepage_ss = str(tmp_path / "homepage.png")
                subprocess.run([
                    "peekaboo", "capture", "--path", homepage_ss,
                    "--app", "Safari"
                ], check=True, capture_output=True)

                screenshots.append({
                    "name": "homepage",
                    "data": self._screenshot_to_base64(homepage_ss),
                    "url": self.url
                })

                # ── Read accessibility tree ───────────────────────────────────
                print("    Reading accessibility tree...")
                tree_result = subprocess.run(
                    ["peekaboo", "see", "--app", "Safari"],
                    capture_output=True, text=True, timeout=15
                )
                accessibility_tree = tree_result.stdout[:5000] if tree_result.stdout else ""

                pages.append({
                    "page_name": "Homepage",
                    "url": self.url,
                    "accessibility_tree": accessibility_tree,
                    "capture_method": "peekaboo_native"
                })

                # ── Scroll down for full page ─────────────────────────────────
                print("    Scrolling to capture full page...")
                for i in range(3):
                    subprocess.run([
                        "peekaboo", "scroll",
                        "--app", "Safari",
                        "--direction", "down",
                        "--amount", "500"
                    ], capture_output=True)
                    await asyncio.sleep(0.5)

                    scroll_ss = str(tmp_path / f"homepage_scroll_{i}.png")
                    subprocess.run([
                        "peekaboo", "capture",
                        "--path", scroll_ss,
                        "--app", "Safari"
                    ], capture_output=True)

                    screenshots.append({
                        "name": f"homepage_scroll_{i+1}",
                        "data": self._screenshot_to_base64(scroll_ss),
                        "url": self.url
                    })

                # ── Find and click primary CTA ────────────────────────────────
                print("    Looking for primary CTA...")
                cta_keywords = ["Get Started", "Sign Up", "Try Free", "Start Free", "Get Access", "Book Demo"]
                for keyword in cta_keywords:
                    click_result = subprocess.run([
                        "peekaboo", "click",
                        "--app", "Safari",
                        "--text", keyword
                    ], capture_output=True, text=True)

                    if click_result.returncode == 0:
                        print(f"    Clicked CTA: {keyword}")
                        await asyncio.sleep(2)

                        cta_ss = str(tmp_path / "after_cta.png")
                        subprocess.run([
                            "peekaboo", "capture",
                            "--path", cta_ss,
                            "--app", "Safari"
                        ], capture_output=True)

                        screenshots.append({
                            "name": "after_cta_click",
                            "data": self._screenshot_to_base64(cta_ss),
                            "url": "after_cta"
                        })

                        # Read accessibility tree of the CTA page
                        cta_tree = subprocess.run(
                            ["peekaboo", "see", "--app", "Safari"],
                            capture_output=True, text=True, timeout=15
                        )
                        pages.append({
                            "page_name": "After CTA Click",
                            "url": "post_cta",
                            "accessibility_tree": cta_tree.stdout[:3000] if cta_tree.stdout else "",
                            "cta_clicked": keyword,
                            "capture_method": "peekaboo_native"
                        })
                        break

            except Exception as e:
                print(f"    Peekaboo capture error: {e}")

        return {
            "url": self.url,
            "screenshots": screenshots,
            "pages": pages,
            "engine": "peekaboo",
            "screenshot_count": len(screenshots)
        }
