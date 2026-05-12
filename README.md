# 🔍 Startup Auditor

**AI-powered startup website audit tool.**

Point it at any startup URL. It navigates the site, screenshots every key screen, reads the UI, and generates an honest audit report — messaging, CTAs, onboarding friction, trust signals, and specific fixes.

I run this before every advisory call. It catches the obvious problems in 2 minutes so we can spend our time on the harder ones.

Two engines: **Playwright** (Windows/Linux/Mac) and **Peekaboo** (Mac only, native screen capture).

---

## What you get

```
Startup Audit Report
URL: https://example.com

Score Summary
─────────────────────────────────────
Clarity              6/10  Needs work
CTA Effectiveness    5/10  Needs work
Trust Signals        7/10  Good
Onboarding Friction  4/10  High friction
Messaging Fit        6/10  Needs work
Mobile Experience    8/10  Good
Overall              6/10  Validate First
─────────────────────────────────────

Top 3 things to fix this week:
1. Change the headline — specificity wins
2. Remove 2 CTAs above the fold
3. Cut signup to 2 steps
```

See a full example report: [examples/sample_report.md](examples/sample_report.md)

---

## Setup

**Requirements:** Python 3.10+, Anthropic API key (free at [console.anthropic.com](https://console.anthropic.com))

```bash
# Clone
git clone https://github.com/ibmlachezar/startup-auditor
cd startup-auditor

# Install
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Mac/Linux

pip install -r requirements.txt
playwright install chromium

# API key
copy .env.example .env    # Windows
cp .env.example .env      # Mac/Linux
# Edit .env and add your ANTHROPIC_API_KEY
```

---

## Usage

```bash
# Audit any startup (auto-detects best engine)
python audit.py --url https://nfuse.ai

# Force Playwright engine (Windows/Linux/Mac)
python audit.py --url https://example.com --mode playwright

# Force Peekaboo engine (Mac only — more powerful)
python audit.py --url https://example.com --mode peekaboo

# Custom output directory
python audit.py --url https://example.com --output my-reports
```

Reports are saved to `reports/audit_<domain>_<timestamp>.md`

---

## The two engines

### Playwright (recommended for most users)

Cross-platform. Works on Windows, Linux, and Mac.
Captures screenshots via Chromium browser.
Reads page structure, CTAs, forms, and navigation.

```bash
# Already installed via requirements.txt
playwright install chromium
python audit.py --url https://example.com --mode playwright
```

### Peekaboo (Mac only — more powerful)

Uses native macOS screen capture and accessibility primitives.
Reads the full accessibility tree — knows what every element actually is.
More reliable, works across any app.

```bash
# Install Peekaboo
brew install steipete/tap/peekaboo

python audit.py --url https://example.com --mode peekaboo
```

---

## What the audit covers

**Clarity** — Can a smart person understand what this product does in 5 seconds?

**CTA Effectiveness** — Is there one clear primary action? Is it above the fold?

**Trust Signals** — Social proof, credibility markers, risk reducers.

**Onboarding Friction** — How many steps from landing to first value?

**Messaging Fit** — Does the language match how the target customer talks?

**Mobile Experience** — Does it work on mobile?

---

## Built by

**Lachezar Atanasov** — Head of AI Product, AI startup founder, advisor to multiple AI companies.

→ [lachezaratanasov.com](https://lachezaratanasov.com)
→ [LinkedIn](https://www.linkedin.com/in/lachezar-atanasov198/)

Other open source tools:
→ [career-ops](https://github.com/ibmlachezar/career-ops) — AI job search system
→ [ai-product-toolkit](https://github.com/ibmlachezar/ai-product-toolkit) — AI PM tools
→ [multi-agent-patterns](https://github.com/ibmlachezar/multi-agent-patterns) — A2A + ADK patterns

---

## Contributing

Found a bug? Have an improvement? Open an issue or PR.

## License

MIT
