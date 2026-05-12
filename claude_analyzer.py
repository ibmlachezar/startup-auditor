"""
Claude Analyzer — The brain of the startup audit

Takes captured screenshots and page data,
sends them to Claude with a structured audit framework,
and generates a detailed report with specific recommendations.

The audit framework is based on what actually matters
for early-stage startup conversion — not generic UX advice.
"""

import anthropic
import base64
from datetime import datetime


AUDIT_SYSTEM_PROMPT = """You are a senior AI product strategist and startup advisor with deep experience evaluating early-stage startup websites.

You have been given screenshots and page data from a startup's website. Your job is to produce an honest, specific, actionable audit report.

You are NOT a generic UX consultant. You think like someone who:
- Has advised dozens of AI startups
- Knows the difference between a website that converts and one that doesn't
- Can read a homepage in 5 seconds and know whether it will work
- Gives specific, honest feedback — not generic best practices

Your audit covers 6 dimensions:

1. CLARITY (0-10)
   Can a smart person understand what this product does in 5 seconds?
   Is the value proposition specific or vague?
   Does the headline speak to the buyer's actual problem?

2. CTA EFFECTIVENESS (0-10)
   Is there one clear primary action?
   Is it above the fold?
   Does the CTA text communicate value or just say "Sign Up"?
   Is there friction in the signup flow?

3. TRUST SIGNALS (0-10)
   Social proof — logos, testimonials, user counts?
   Credibility — team, press, investors?
   Risk reducers — free trial, no credit card, money back?

4. ONBOARDING FRICTION (0-10, higher = less friction)
   How many steps from landing to first value?
   What does the user have to give up before getting value?
   Is there a demo or preview before signup?

5. MESSAGING FIT (0-10)
   Does the language match how the target customer talks?
   Are they selling features or outcomes?
   Is the ICP (ideal customer profile) clear from the copy?

6. MOBILE EXPERIENCE (0-10)
   Does it work on mobile?
   Is the CTA accessible on mobile?

Be specific. Reference actual copy from the screenshots.
Point to real elements — not hypothetical ones.
Give specific rewrite suggestions for the most important problems.

Format your response as a structured Markdown report."""


AUDIT_USER_PROMPT = """Please audit this startup website.

URL: {url}
Captured: {timestamp}
Engine: {engine}

Pages captured:
{pages_summary}

Based on the screenshots and page data provided, generate a complete audit report."""


class ClaudeAnalyzer:
    """Uses Claude to analyze captured website data and generate an audit report."""

    def __init__(self):
        self.client = anthropic.Anthropic()

    async def analyze(self, url: str, capture_data: dict) -> str:
        """
        Analyze the captured website data and generate an audit report.

        Args:
            url: The audited URL
            capture_data: Dict with screenshots and page data from the engine

        Returns:
            Full audit report as a Markdown string
        """
        # Build the message content
        content = []

        # Add page data as text
        pages_summary = self._build_pages_summary(capture_data["pages"])
        user_text = AUDIT_USER_PROMPT.format(
            url=url,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
            engine=capture_data.get("engine", "unknown"),
            pages_summary=pages_summary
        )
        content.append({"type": "text", "text": user_text})

        # Add screenshots
        for i, screenshot in enumerate(capture_data["screenshots"][:6]):  # Max 6 screenshots
            content.append({
                "type": "text",
                "text": f"\nScreenshot {i+1}: {screenshot['name']} ({screenshot.get('url', '')})"
            })
            content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": screenshot["data"]
                }
            })

        content.append({
            "type": "text",
            "text": "\nNow generate the complete audit report. Be specific, honest, and actionable."
        })

        # Call Claude
        message = self.client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=4000,
            system=AUDIT_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": content}]
        )

        raw_report = message.content[0].text

        # Wrap in a proper report structure
        report = self._format_report(url, raw_report, capture_data)
        return report

    def _build_pages_summary(self, pages: list) -> str:
        """Build a text summary of captured pages."""
        if not pages:
            return "No page data captured."

        summaries = []
        for page in pages:
            lines = [f"--- {page.get('page_name', 'Unknown')} ---"]
            if page.get("title"):
                lines.append(f"Title: {page['title']}")
            if page.get("url"):
                lines.append(f"URL: {page['url']}")
            if page.get("h1"):
                lines.append(f"H1: {page['h1']}")
            if page.get("h2s"):
                lines.append(f"H2s: {', '.join(page['h2s'][:3])}")
            if page.get("metaDesc"):
                lines.append(f"Meta: {page['metaDesc'][:200]}")
            if page.get("buttons"):
                ctas = [b["text"] for b in page["buttons"][:8] if b.get("text")]
                lines.append(f"CTAs/Buttons: {', '.join(ctas)}")
            if page.get("navItems"):
                nav = [n["text"] for n in page["navItems"][:6] if n.get("text")]
                lines.append(f"Navigation: {', '.join(nav)}")
            if page.get("forms"):
                for form in page["forms"][:2]:
                    inputs = [i.get("placeholder") or i.get("type", "field") for i in form.get("inputs", [])]
                    if inputs:
                        lines.append(f"Form fields: {', '.join(inputs[:6])}")
            if page.get("bodyText"):
                lines.append(f"Content preview: {page['bodyText'][:500]}")
            if page.get("accessibility_tree"):
                lines.append(f"Accessibility tree: {page['accessibility_tree'][:800]}")
            summaries.append("\n".join(lines))

        return "\n\n".join(summaries)

    def _format_report(self, url: str, analysis: str, capture_data: dict) -> str:
        """Wrap the Claude analysis in a proper report structure."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        engine = capture_data.get("engine", "unknown")
        screenshot_count = capture_data.get("screenshot_count", 0)
        page_count = len(capture_data.get("pages", []))

        header = f"""# Startup Audit Report
**URL:** {url}
**Date:** {timestamp}
**Engine:** {engine}
**Screenshots captured:** {screenshot_count}
**Pages analyzed:** {page_count}

---

*Generated by [startup-auditor](https://github.com/ibmlachezar/startup-auditor) — built by [Lachezar Atanasov](https://lachezaratanasov.com)*

---

"""
        return header + analysis
