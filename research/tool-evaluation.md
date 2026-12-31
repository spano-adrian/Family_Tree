# Repository and tool evaluation

**Reviewed:** 2026-12-30
**Scope:** Public documentation, repository manifests and licenses, and
GitHub commit/release metadata for the seven repositories requested.
This is a desk review, not a code audit, dependency scan, installation, or
performance test. No repository was cloned, installed, or integrated.

## Context and recommendation

This review originally recommended Gramps Desktop with CSV and
standard-library Python. The family later decided Gramps is not suitable
as the canonical editing workflow and selected a custom local-first SQLite
store. The current implementation plan is documented in the project brief;
this review remains a comparison of the seven requested third-party
repositories, not an endorsement of Gramps.

Keep original records and sensitive information about living people in the
private archive, not in this repository. Do not send such records to hosted
AI or browser services without an explicit privacy decision.

**Current direction:** build the project-owned SQLite store and a human
review workflow in stages; retain CSV and GEDCOM for portability. Gramps
is optional interchange only. Tropy remains a candidate for a local
document-photo catalogue and Kraken an optional, isolated OCR/HTR tool if
a representative test shows it helps. Use `awesome-genealogy` as a
discovery index. Gramps Web is not selected. Playwright may help test a
future web workflow. The two autonomous agent/browser repositories do not
currently justify duplicating the project's agents or adding another
model/browser layer.

| Candidate | Fit for this project | Recommended use mode | Decision now |
| --- | --- | --- | --- |
| [genealogy_agent](https://github.com/pdgoldsmith/genealogy_agent) | Overlaps the existing evidence-first agents; early scaffold | No adoption; inspect public source only if a specific feature is needed | Defer |
| [awesome-genealogy](https://github.com/lgg/awesome-genealogy) | Useful discovery list, not software to integrate | Reference website | Use as a research index |
| [Playwright](https://github.com/microsoft/playwright) | Useful for deterministic web-app testing; not genealogy research itself | Optional development/test dependency | Defer until a web test needs it |
| [openbrowser](https://github.com/ntegrals/openbrowser) | Autonomous browsing overlaps agents and adds hosted-model exposure | None recommended | Do not adopt now |
| [Kraken](https://github.com/mittagessen/kraken) | Relevant local OCR/HTR candidate for historical scans | Isolated local CLI/environment, optional later | Evaluate on a suitable sample |
| [Tropy](https://github.com/tropy/tropy) | Direct fit for organizing and describing research photographs | Installed desktop application, kept with private archive | Strong candidate to evaluate |
| [Gramps Web](https://github.com/gramps-project/gramps-web) | Potential family collaboration interface; existing clone is frontend only | Complete self-hosted application, including separate API | Defer until collaboration is needed |

## Candidate assessments

### 1. `pdgoldsmith/genealogy_agent`

- **Problem and capabilities:** A Python genealogy-agent scaffold that
  parses GEDCOM, offers document/PDF extraction with a Kraken adapter,
  extracts text from web pages, provides an MCP-style client interface
  for historical context, and represents findings with citations and
  human review. These are project README claims; this review did not run
  the code or assess their accuracy.
- **Language and dependencies:** Python; `pyproject.toml` requires Python
  3.11 or later and declares no core runtime dependencies. OCR is an
  optional `kraken>=5.3` extra. Its README's sample model/backend choices
  and the separately installed extras still need verification before use.
- **License:** Apache-2.0. Redistribution and modified copies have notice
  and license conditions; see the [license](https://github.com/pdgoldsmith/genealogy_agent/blob/main/LICENSE).
- **Maintenance:** Latest repository commit was 2026-04-08, the initial
  scaffold; no GitHub release was listed on the review date. This is a
  small, recently created project, not evidence of a sustained release
  track. See [commits](https://github.com/pdgoldsmith/genealogy_agent/commits/main/)
  and [releases](https://github.com/pdgoldsmith/genealogy_agent/releases).
- **Security and privacy:** Web extraction and LLM backends can expose
  search terms, retrieved pages, or supplied context to remote services,
  depending on configuration. Do not submit private family documents or
  living-person details to a hosted provider. Treat extracted claims as
  proposals and inspect the implementation, model endpoints, logging,
  and file handling before any trial.
- **Integration/use mode:** No dependency, API, or MCP server is justified
  now. The repository's `MCPClient` description is a client interface,
  not proof of an independently usable MCP server. Prefer the existing
  project agents. Revisit a narrow capability only if it solves a
  demonstrated gap; do not replace the current evidence and review rules.

### 2. `lgg/awesome-genealogy`

- **Problem and capabilities:** A curated Markdown index of genealogy
  applications, web/self-hosted systems, research/transcription tools,
  developer libraries, GEDCOM standards, archives, and APIs. It is useful
  for discovering candidates, not as an application or a source of
  genealogical evidence.
- **Language and dependencies:** Markdown/documentation; no runtime
  dependencies or service.
- **License:** CC0-1.0 applies to the list as published. It does **not**
  change the separate licenses, access conditions, or privacy policies
  of linked products and archives. See the
  [license](https://github.com/lgg/awesome-genealogy/blob/master/LICENSE)
  and [resource-label notes](https://github.com/lgg/awesome-genealogy/blob/master/README.md#resource-labels).
- **Maintenance:** Latest commit was 2026-12-27; no GitHub release was
  listed. It has recent curation activity, but every entry can change or
  become outdated. See [commits](https://github.com/lgg/awesome-genealogy/commits/master/)
  and [releases](https://github.com/lgg/awesome-genealogy/releases).
- **Security and privacy:** A link in the list is not an endorsement or
  security review. Before using a hosted service, check where family
  data is stored, its sharing defaults, export/delete options, account
  terms, and record-access restrictions.
- **Integration/use mode:** Use the public list as a reference website.
  Do not add it as a code dependency, API, MCP server, or cloned
  repository.

### 3. `microsoft/playwright`

- **Problem and capabilities:** Browser automation and end-to-end testing
  across Chromium, Firefox, and WebKit. The repo README also points to
  language bindings and separate Playwright CLI/MCP projects; those are
  not all the same repository or integration.
- **Language and dependencies:** The repository is a TypeScript
  monorepo; its package manifest specifies Node.js 20 or later, npm
  workspaces, a substantial development dependency tree, and separately
  managed browser binaries. Python, Java, and .NET bindings are also
  documented.
- **License:** Apache-2.0; preserve the license and notices when
  redistributing. See the [license](https://github.com/microsoft/playwright/blob/main/LICENSE).
- **Maintenance:** Latest commit was 2026-12-30. Latest stable GitHub
  release observed was `v1.66.1`, published 2026-12-18. This indicates
  active maintenance, not that every dependency or browser version is
  risk-free. See [commits](https://github.com/microsoft/playwright/commits/main/)
  and [releases](https://github.com/microsoft/playwright/releases).
- **Security and privacy:** Playwright explicitly says it is not a
  security boundary for untrusted sites. Its security model warns that
  Chromium sandboxing is off by default, reports can execute page content,
  and a Playwright server has no authentication and is not
  multi-tenant. Use isolated test data and a container/VM for untrusted
  sites; do not expose a browser-control server to a network. See the
  [security model](https://github.com/microsoft/playwright/blob/main/SECURITY_MODEL.md).
- **Integration/use mode:** If a local web application later needs
  repeatable UI tests, add a pinned Playwright development/test dependency
  and test only fictional data. Do not use it as an autonomous genealogy
  researcher. The Playwright MCP server and agent CLI are separate
  projects; do not configure them by default.

### 4. `ntegrals/openbrowser`

- **Problem and capabilities:** A TypeScript toolkit and CLI for
  autonomous browser agents: navigation, clicking, extraction, an
  interactive REPL, several LLM providers, session/replay features, and a
  sandbox that advertises limits and domain restrictions.
- **Language and dependencies:** TypeScript monorepo managed with Bun.
  The core manifest includes Playwright, the Vercel AI SDK and provider
  adapters for OpenAI, Anthropic, and Google, plus schema/content
  conversion utilities. It requires provider credentials for model-backed
  runs and has a separate CLI and sandbox package.
- **License:** MIT; retain its notice in redistributed copies. See the
  [license](https://github.com/ntegrals/openbrowser/blob/master/LICENSE).
- **Maintenance:** Latest commit observed was 2026-03-30; no GitHub
  release was listed, although the package manifests identify version
  1.1.0. Reconcile the release/distribution process and review the exact
  source before relying on its README's “production-ready” claim. See
  [commits](https://github.com/ntegrals/openbrowser/commits/master/)
  and [releases](https://github.com/ntegrals/openbrowser/releases).
- **Security and privacy:** Autonomous agents can follow page
  instructions, submit forms, and encounter prompt-injection content.
  Browser text and tasks may be sent to the configured model provider;
  API keys, cookies, recordings, and traces are also sensitive. Domain
  allowlists and a sandbox reduce exposure but should not be treated as
  proof that an agent is safe for family research or credentials.
- **Integration/use mode:** No API/MCP or dependency integration
  recommended. It duplicates browser-agent functionality while adding
  external model calls. If a future isolated experiment is justified,
  use a disposable environment, fictional data, strict domain limits,
  no logged-in sessions, and human approval for all writes.

### 5. `mittagessen/kraken`

- **Problem and capabilities:** A command-line OCR/HTR engine for
  historical and non-Latin-script material. It supports trainable layout
  analysis, reading order and recognition; right-to-left and
  top-to-bottom scripts; and ALTO, PageXML, hOCR and related output.
  Recognition requires a suitable model; the engine alone does not
  guarantee accurate handwriting transcription.
- **Language and dependencies:** Python 3.10 through 3.14 (`<3.15` in
  the current `pyproject.toml`). Runtime dependencies include PyTorch
  and torchvision, NumPy, SciPy, Pillow, scikit-image and other ML/image
  packages; direct PDF support is an optional `pyvips` extra. The
  environment currently has Python 3.15.3, so it does not meet the
  declared Python range; an isolated compatible interpreter would be
  required to evaluate Kraken.
- **License:** Apache-2.0 for the code. Downloaded recognition models
  have their own licenses and terms, which must be checked individually.
  See the [license](https://github.com/mittagessen/kraken/blob/main/LICENSE)
  and [project manifest](https://github.com/mittagessen/kraken/blob/main/pyproject.toml).
- **Maintenance:** Version `7.3` was released 2026-12-04; the latest
  commit observed was also 2026-12-04. See [release](https://github.com/mittagessen/kraken/releases/tag/7.3)
  and [commits](https://github.com/mittagessen/kraken/commits/main/).
- **Security and privacy:** Inference can be run locally, which avoids
  sending scans to an OCR service. Installing it brings a sizeable
  machine-learning dependency tree; model downloads come from external
  repositories and model licensing is separate. Keep the image and
  output in the private archive, validate model provenance, and compare
  results against a human transcription.
- **Integration/use mode:** If a useful accuracy test is approved,
  evaluate Kraken as an isolated local CLI/optional OCR environment,
  not a core project dependency or hosted API. Test first on a
  representative, non-sensitive sample and record model/version and
  corrections. Do not automate acceptance of names, relationships, or
  dates.

### 6. `tropy/tropy`

- **Problem and capabilities:** A desktop research-photo catalogue for
  importing and grouping photographs of source material, describing
  items with configurable metadata templates, adding tags and notes
  (including transcriptions), and searching its catalogue. It supports
  JSON-LD export. It complements rather than replaces the project-owned
  SQLite genealogy store. Tropy documentation explicitly says it is not
  a citation manager or web-publishing platform.
- **Language and dependencies:** JavaScript/Electron desktop app. The
  source manifest currently requires Node.js 24 or later and npm 12 or
  later for development builds; its dependencies include SQLite,
  Electron, image-processing libraries, and UI packages. End users can
  use the packaged Windows application without building the repository.
- **License:** The package manifest declares `AGPL-3.0-or-later`; the
  repository license text specifies AGPL-3.0. The GitHub API's SPDX
  metadata was `NOASSERTION`, so use the checked manifest and license
  text rather than assuming metadata is definitive. AGPL obligations
  matter if modified software is redistributed or offered as a network
  service; this is not a license on the family's records. See
  [license](https://github.com/tropy/tropy/blob/main/LICENSE) and
  [package manifest](https://github.com/tropy/tropy/blob/main/package.json).
- **Maintenance:** Latest commit observed was 2026-12-22. Latest GitHub
  release was the prerelease `v1.18.0-beta.10`, published 2026-12-10;
  treat that as beta, not a stable release. See [commits](https://github.com/tropy/tropy/commits/main/)
  and [releases](https://github.com/tropy/tropy/releases).
- **Security and privacy:** Tropy documentation describes it as
  operating on a personal computer rather than a server. This is a good
  fit for private cataloguing, but the user remains responsible for
  device security, backups, file permissions, and keeping the original
  scans outside Git. Its documentation also notes that photo files and
  the Tropy project are separate concerns; verify paths and backups
  before reorganizing the archive. See [Tropy Basics](https://docs.tropy.org/readme.md).
- **Integration/use mode:** Best candidate to trial as an installed
  desktop application alongside the private archive, not as a runtime
  dependency, API, or MCP server. It can help organize source metadata
  and transcriptions, but SQLite should remain the genealogy record.
  Verify JSON-LD export and metadata mapping before making
  Tropy the only catalogue.

### 7. `gramps-project/gramps-web`

- **Problem and capabilities:** The repository is the Gramps Web
  **frontend**. The full web application provides collaborative
  genealogy records, sources/citations/media, research tasks, privacy
  controls, revision history, charts, maps, timelines, and GEDCOM /
  Gramps XML interchange. Its separate [Gramps Web API](https://github.com/gramps-project/gramps-web-api)
  is the Python REST backend that queries and modifies a Gramps tree.
- **Language and dependencies:** This frontend is JavaScript using Lit
  web components, with npm dependencies including map and UI libraries.
  Running the actual service also requires the separate Python
  Gramps Web API, Gramps data layer, and deployment/storage services;
  the frontend clone by itself is not an application server.
- **License:** AGPL-3.0-or-later for the frontend. The AGPL's network
  source provisions may apply when modified versions are offered over a
  network; review obligations before modifying or distributing a
  deployed service. Family data is not thereby licensed under AGPL.
  See the [license](https://github.com/gramps-project/gramps-web/blob/main/LICENSE)
  and [package manifest](https://github.com/gramps-project/gramps-web/blob/main/package.json).
- **Maintenance:** Latest commit observed was 2026-12-30; release
  `v26.12.1` was published 2026-12-20. See [commits](https://github.com/gramps-project/gramps-web/commits/main/)
  and [releases](https://github.com/gramps-project/gramps-web/releases).
- **Security and privacy:** Self-hosting gives greater control but
  requires secure authentication, TLS, restricted access, updates, and
  tested backups, especially if exposed to the internet. A hosted
  provider stores/processes family data under that provider's
  arrangements. The project documents role-based sharing and record
  privacy, but those features do not replace server security or consent.
  See [installation choices](https://www.grampsweb.org/install_setup/setup/).
- **Integration/use mode:** If relatives later need shared access,
  evaluate the complete Docker Compose/self-hosted application in an
  isolated test tree. The existing frontend clone is useful for
  inspection only, not a live service. The backend exposes a REST API;
  no MCP server is established by this repository. Do not expose the
  current tree or upload source scans until hosting, access, backup, and
  living-person privacy decisions are explicit.

## Cross-cutting decisions

1. **Do not add everything to the codebase.** Apps, browser frameworks,
   OCR engines, and research indexes solve different problems. Use the
   least complex tool that meets a demonstrated need.
2. **Keep source images private and immutable.** A catalogue or OCR
   product should point to originals in the private, backed-up archive;
   it should not move originals into Git or overwrite them.
3. **Keep human review at the evidence boundary.** OCR and agents can
   produce candidate readings. People approve transcriptions, source
   links, identity decisions, and tree changes.
4. **Treat licenses at the right layer.** Repository license metadata,
   application code, third-party dependencies, OCR models, source
   documents, and family data can have different terms. This summary
   is not legal advice.
5. **Recheck before adoption.** Release state, dependency versions,
   license terms, hosted-service policies, and security guidance can
   change. Pin versions and repeat the relevant review before
   installation or integration.

## Sources and review date

Repository facts below were checked on **2026-12-30** using the public
README, license and package/dependency manifests (where present), and
GitHub commits/releases endpoints. Product capabilities and privacy
statements use the linked project documentation. “No GitHub release
listed” means the GitHub releases endpoint returned no release at the
time checked; it does not rule out packages published elsewhere.

- [genealogy_agent README](https://github.com/pdgoldsmith/genealogy_agent/blob/main/README.md),
  [pyproject.toml](https://github.com/pdgoldsmith/genealogy_agent/blob/main/pyproject.toml),
  [LICENSE](https://github.com/pdgoldsmith/genealogy_agent/blob/main/LICENSE),
  [commits](https://github.com/pdgoldsmith/genealogy_agent/commits/main/),
  [releases](https://github.com/pdgoldsmith/genealogy_agent/releases).
- [awesome-genealogy README](https://github.com/lgg/awesome-genealogy/blob/master/README.md),
  [LICENSE](https://github.com/lgg/awesome-genealogy/blob/master/LICENSE),
  [commits](https://github.com/lgg/awesome-genealogy/commits/master/),
  [releases](https://github.com/lgg/awesome-genealogy/releases).
- [Playwright README](https://github.com/microsoft/playwright/blob/main/README.md),
  [package.json](https://github.com/microsoft/playwright/blob/main/package.json),
  [LICENSE](https://github.com/microsoft/playwright/blob/main/LICENSE),
  [SECURITY_MODEL.md](https://github.com/microsoft/playwright/blob/main/SECURITY_MODEL.md),
  [commits](https://github.com/microsoft/playwright/commits/main/),
  [releases](https://github.com/microsoft/playwright/releases).
- [Open Browser README](https://github.com/ntegrals/openbrowser/blob/master/README.md),
  [root package.json](https://github.com/ntegrals/openbrowser/blob/master/package.json),
  [core package.json](https://github.com/ntegrals/openbrowser/blob/master/packages/core/package.json),
  [LICENSE](https://github.com/ntegrals/openbrowser/blob/master/LICENSE),
  [commits](https://github.com/ntegrals/openbrowser/commits/master/),
  [releases](https://github.com/ntegrals/openbrowser/releases).
- [Kraken README](https://github.com/mittagessen/kraken/blob/main/README.rst),
  [pyproject.toml](https://github.com/mittagessen/kraken/blob/main/pyproject.toml),
  [LICENSE](https://github.com/mittagessen/kraken/blob/main/LICENSE),
  [commits](https://github.com/mittagessen/kraken/commits/main/),
  [releases](https://github.com/mittagessen/kraken/releases).
- [Tropy README](https://github.com/tropy/tropy/blob/main/README.md),
  [package.json](https://github.com/tropy/tropy/blob/main/package.json),
  [LICENSE](https://github.com/tropy/tropy/blob/main/LICENSE),
  [Tropy Basics](https://docs.tropy.org/readme.md),
  [commits](https://github.com/tropy/tropy/commits/main/),
  [releases](https://github.com/tropy/tropy/releases).
- [Gramps Web README](https://github.com/gramps-project/gramps-web/blob/main/README.md),
  [package.json](https://github.com/gramps-project/gramps-web/blob/main/package.json),
  [LICENSE](https://github.com/gramps-project/gramps-web/blob/main/LICENSE),
  [Gramps Web API README](https://github.com/gramps-project/gramps-web-api/blob/main/README.md),
  [installation and hosting choices](https://www.grampsweb.org/install_setup/setup/),
  [commits](https://github.com/gramps-project/gramps-web/commits/main/),
  [releases](https://github.com/gramps-project/gramps-web/releases).
