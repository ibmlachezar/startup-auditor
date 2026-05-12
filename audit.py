"""
startup-auditor — AI-powered startup website audit tool

Usage:
    python audit.py --url https://example.com
    python audit.py --url https://example.com --mode playwright   (Windows/Linux/Mac)
    python audit.py --url https://example.com --mode peekaboo     (Mac only)

What it does:
    1. Navigates the startup's website autonomously
    2. Screenshots every key screen in the flow
    3. Reads UI elements and page structure
    4. Claude analyzes messaging, friction, CTAs, trust signals
    5. Generates a full audit report with specific recommendations

Built by Lachezar Atanasov — lachezaratanasov.com
"""

import argparse
import asyncio
import sys
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def check_requirements():
    """Check that required environment variables are set."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY not set.")
        print("Get one free at: https://console.anthropic.com")
        print("Then add it to your .env file: ANTHROPIC_API_KEY=your_key_here")
        sys.exit(1)


def detect_mode():
    """Auto-detect the best engine for this OS."""
    if sys.platform == "darwin":
        # Check if Peekaboo is installed
        import shutil
        if shutil.which("peekaboo"):
            return "peekaboo"
    return "playwright"


async def run_audit(url: str, mode: str, output_dir: str = "reports"):
    """
    Run a full startup audit on the given URL.

    Args:
        url: The startup URL to audit
        mode: 'playwright' or 'peekaboo'
        output_dir: Directory to save the report
    """
    print(f"\n{'='*60}")
    print(f"  Startup Auditor")
    print(f"  URL: {url}")
    print(f"  Engine: {mode}")
    print(f"{'='*60}\n")

    # Step 1: Capture screenshots and page data
    print("Step 1/3: Capturing website...")

    if mode == "playwright":
        from engines.playwright_engine import PlaywrightEngine
        engine = PlaywrightEngine(url)
    elif mode == "peekaboo":
        from engines.peekaboo_engine import PeekabooEngine
        engine = PeekabooEngine(url)
    else:
        print(f"Unknown mode: {mode}. Use 'playwright' or 'peekaboo'")
        sys.exit(1)

    capture_data = await engine.capture()
    print(f"  ✓ Captured {len(capture_data['screenshots'])} screenshots")
    print(f"  ✓ Found {len(capture_data['pages'])} pages")

    # Step 2: Analyze with Claude
    print("\nStep 2/3: Analyzing with Claude...")
    from analyzer.claude_analyzer import ClaudeAnalyzer
    analyzer = ClaudeAnalyzer()
    report_data = await analyzer.analyze(url, capture_data)
    print("  ✓ Analysis complete")

    # Step 3: Generate report
    print("\nStep 3/3: Generating report...")
    Path(output_dir).mkdir(exist_ok=True)

    # Create filename from URL
    domain = url.replace("https://", "").replace("http://", "").replace("/", "-").split("?")[0]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = Path(output_dir) / f"audit_{domain}_{timestamp}.md"

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_data)

    print(f"  ✓ Report saved: {report_path}")

    print(f"\n{'='*60}")
    print(f"  Audit complete!")
    print(f"  Report: {report_path}")
    print(f"{'='*60}\n")

    # Print a preview
    lines = report_data.split("\n")
    preview = "\n".join(lines[:30])
    print("REPORT PREVIEW:\n")
    print(preview)
    if len(lines) > 30:
        print(f"\n... ({len(lines) - 30} more lines in the full report)")

    return str(report_path)


def main():
    parser = argparse.ArgumentParser(
        description="AI-powered startup website audit tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python audit.py --url https://nfuse.ai
  python audit.py --url https://example.com --mode playwright
  python audit.py --url https://example.com --mode peekaboo

Modes:
  playwright  Cross-platform (Windows, Linux, Mac) — runs in a browser
  peekaboo    Mac only — uses native macOS screen capture (more powerful)
  auto        Detect best option for your OS (default)
        """
    )
    parser.add_argument(
        "--url",
        required=True,
        help="The startup URL to audit (e.g. https://example.com)"
    )
    parser.add_argument(
        "--mode",
        choices=["playwright", "peekaboo", "auto"],
        default="auto",
        help="Engine to use: playwright (cross-platform), peekaboo (Mac only), auto (detect)"
    )
    parser.add_argument(
        "--output",
        default="reports",
        help="Directory to save reports (default: reports/)"
    )

    args = parser.parse_args()

    # Validate URL
    if not args.url.startswith(("http://", "https://")):
        args.url = "https://" + args.url

    # Check requirements
    check_requirements()

    # Detect mode if auto
    mode = args.mode
    if mode == "auto":
        mode = detect_mode()
        print(f"Auto-detected engine: {mode}")

    # Run the audit
    asyncio.run(run_audit(args.url, mode, args.output))


if __name__ == "__main__":
    main()
