# Developer website

[Русский](WEBSITE.md) · **English**

[Full portfolio](PORTFOLIO.en.md)

## Architecture

Static bilingual showcase without an application server, external fonts, analytics, JavaScript libraries or new runtime dependencies. It uses existing SVGs, system fonts, responsive CSS and a small local theme switch. Without JavaScript, both language pages, system theme and all resources remain available. Projects, releases and dates come from two validated public snapshots; textual outcomes are based on the portfolio.

`scripts/build_website.py` creates only two HTML pages, CSS, JS, 14 SVGs, one PNG social preview, a sitemap.xml and a hash manifest in a new directory outside the repository. The build checks snapshot consistency, HTML links, structure, SVGs and a 160,000-byte budget. Generated files are not committed.

## Search discoverability

Both language pages contain self-referential absolute canonical URLs, reciprocal absolute hreflang links for ru and en, and x-default pointing to the Russian landing page. sitemap.xml lists the two canonical URLs. Open Graph and X card metadata reference a shared 1200×630 branded PNG (6,610 bytes), localized alternative text and page metadata. The preview uses the accepted dark palette and TalonSQU emblem. The build verifies dimensions, PNG header and exact SHA-256; public verification also checks MIME type and bytes. Actual preview rendering depends on the platform and its cache. The generator and tests validate metadata, and the public check verifies exact sitemap bytes. This establishes technical readiness for indexing, not a guarantee of inclusion or ranking. The shared host's root robots.txt is outside this repository's control.

## Structured data

Each HTML page contains one inert Schema.org JSON-LD block of type ProfilePage, with Person as its main entity and a WebSite relation. The TalonSQU name and verified GitHub profile link match visible content; person and website identifiers are shared across languages, while page title, description and URL are localized. The markup adds no personal contact details, real name, employer, ratings or unverified achievements. The validator requires exact JSON-LD content and rejects duplicate or substituted data and unexpected scripts. CSP is unchanged. Search engine support for the markup does not guarantee a rich result.

## Checks and deployment

CI builds the site from verified sources in PR and main. After public snapshot refresh, a separate read-only job obtains the exact final SHA, builds the artifact and reads Pages configuration. If Pages is not enabled with GitHub Actions as its source, deployment is skipped with an explicit waiting status. Deployment receives only `pages: write` and `id-token: write`; a separate public check then compares every file byte-for-byte against a fresh build of the same SHA.

Enablement: Settings → Pages → Build and deployment → Source → GitHub Actions. Then Actions → Profile checks → Run workflow → main. [Official instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). Public address: [developer website](https://talonsqu.github.io/TalonSQU/). First deployment verified by [CI 48175870949](https://github.com/TalonSQU/TalonSQU/actions/runs/48175870949): all 19 files matched the exact source build.

## Acceptance

Verify actual deployment and exact bytes, then both themes, language switch, navigation and narrow-screen layout. Structural and byte checks do not replace browser acceptance. Do not change settings in other repositories or add personal information without separate agreement.
