# Sashido01

[Русский](README.md) · **English**

**Software Developer · Python & TypeScript · Backend, Automation & AI-assisted Applications**

I build practical tools and applications, from HTML5 game generation to read-only financial API integrations. My focus is on **clear architecture, reproducible development, and verifiable results**, not just successful compilation.

**Areas of work:** backend services · developer tools · AI-assisted workflows · applications with local data processing

## Selected projects

### [YAPLIX — HTML5 games from text ideas](https://github.com/Sashido01/YAPLIX)

A team project for the **2026 IT Sprint hackathon**. I am the **lead developer and integrator**, responsible for the backend, generation workflows, architecture, and integration of changes.

- Creates self-contained HTML5 games from text prompts, with editing and version history.
- Validates generated content using static checks and sandboxed Chromium with Playwright.
- Uses local SQLite storage, standalone HTML export, and a LAN Arena with QR access and persistent results for compatible games.

**Stack:** TypeScript · Node.js · Hono · SQLite · Playwright · HTML5 Canvas/WebGL

**Verification:** project documentation describes local workflow checks and live generation through Ollama Cloud on Ubuntu Lite. Full verification of all models, platforms, and physical devices is not claimed. See the [candidate verification report](https://github.com/Sashido01/YAPLIX/blob/main/docs/submission-verification.md) and [authors and team contributions](https://github.com/Sashido01/YAPLIX/blob/main/AUTHORS.md).

### [tinvest-devkit — developer tools for T-Invest API](https://github.com/Sashido01/tinvest-devkit)

A reusable Python toolkit for building applications with the T-Invest API while keeping broker integration **strictly read-only**.

- Provides application-owned data models for accounts, operations, positions, portfolios, and market data.
- Preserves financial precision with `Decimal` and supports paginated data retrieval.
- Includes CLI diagnostics (`doctor`), project scaffolding and environment setup (`new`), automated tests, and setup instructions.

**Stack:** Python 3.11+ · T-Invest SDK · pytest · CLI

## Technical toolkit

| Area | Tools and technologies |
| --- | --- |
| Languages | Python, TypeScript, JavaScript, SQL, Bash |
| Backend & data | Node.js, Hono, REST APIs, SQLite |
| Testing | Playwright, pytest, built-in Node.js test runner |
| Development | Linux, Git, CLI, reproducible environment setup |
| Interactive applications | HTML5, Canvas/WebGL, browser-based interfaces |

## Engineering approach

- **Build for real use.** Working workflows and maintainable systems matter more than demos alone.
- **Test actual behavior.** Distinguish automated checks, physical-device testing, and live-service verification.
- **Protect data and respect permissions.** Prefer explicit access boundaries, local processing, and read-only access where appropriate.
- **Document limitations.** Explain what has been tested, what remains unverified, and how to reproduce the result.

**Currently learning:** DevOps/SRE practices, CI/CD, Linux operations, and reliability engineering.

Only public projects are featured in this profile.

---

*For implementation details, current limitations, and attribution, see the respective project repositories.*
