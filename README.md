# android-engineering-standards

[![validate](https://github.com/anirudh3997/ai-android-engineering-standards/actions/workflows/validate.yml/badge.svg)](https://github.com/anirudh3997/ai-android-engineering-standards/actions/workflows/validate.yml)

An Android engineering skill for AI coding agents. It covers Kotlin, Jetpack Compose, architecture, Room migrations, stability, performance, security, accessibility, 16 KB page sizes, Play policy, and AI integration.

`SKILL.md` is a router. An agent reads the short entry point, then opens only the reference files the task needs.

**Verified against:** targetSdk 36, Kotlin 2.x, Compose compiler 2.x — last reviewed 2026-12-20. Android and Play requirements change on a schedule; verify current versions and deadlines before relying on them.

Generated with AI assistance and reviewed by Anirudh Mangalvedhe.

---

## What's inside

- **Skill router** (`SKILL.md`) — when to use, pre-flight checks, non-negotiables, and a task-to-reference table
- **18 reference files** covering architecture, navigation, adaptive UI, Kotlin/Compose, Gradle, KMP, networking, testing, performance, stability, security, accessibility, 16 KB page sizes, Data Safety, AI integration, release, bad/good code pairs, and canonical snippets
- **4 verification scripts** — Gradle gates, ELF alignment check, Compose stability report parser, and a repo validator
- **18 behavioural evals** with pass/fail criteria, the reference each should load, and a scoring table
- **GitHub Actions** checks for frontmatter, reference routing, links, evals, and stale review dates

---

## Installation

Hermes Agent:
```bash
git clone https://github.com/anirudh3997/ai-android-engineering-standards.git ~/.hermes/skills/android-engineering-standards
```

Claude Code:
```bash
git clone https://github.com/anirudh3997/ai-android-engineering-standards.git ~/.claude/skills/android-engineering-standards
```

Other agents: clone into your agent's skills directory, or copy `SKILL.md` and `references/` wherever your agent reads skills from.

---

## Repository layout

```text
android-engineering-standards/
├── SKILL.md                  # Router, pre-flight, non-negotiables, reference index
├── README.md
├── CHANGELOG.md
├── LICENSE                   # MIT
├── evals.md                  # Behaviour checks with pass/fail criteria and scoring
├── scripts/
│   ├── verify.sh             # Gradle gates: ktlintCheck, lintRelease, tests
│   ├── check_elf_alignment.sh# 16 KB page-size check for .so files and APKs
│   ├── compose_stability_report.py  # Summarise Compose compiler stability reports
│   └── check_skill.py        # Validate frontmatter, routing, links, evals
├── .github/workflows/
│   └── validate.yml
└── references/
    ├── architecture.md       # Layers, modules, state, DI, legacy modules
    ├── navigation.md         # Navigation Compose/3, lifecycle effects, predictive back
    ├── adaptive-ui.md        # Window Size Classes, foldables, edge-to-edge, resizing
    ├── kotlin-compose.md     # Kotlin, coroutines, Compose, Strong Skipping
    ├── gradle.md             # Gradle conventions, version catalogs, R8
    ├── kmp.md                # Kotlin Multiplatform
    ├── networking.md         # APIs, caching, offline, WorkManager
    ├── testing.md            # Unit, Compose UI, migration tests, Macrobenchmark
    ├── performance.md        # Startup, jank, memory, size, battery
    ├── stability.md          # Crashes, ANRs, Room migrations, vitals thresholds
    ├── security.md           # Secrets, network security, Keystore, WebView
    ├── accessibility.md      # Accessibility and localization
    ├── page-size.md          # 16 KB page sizes, ELF alignment, Play deadline
    ├── data-safety.md        # Data Safety form, permissions, Play Billing
    ├── ai-integration.md     # On-device/remote LLM features, output validation
    ├── quality-release.md    # Review, release, Play target API policy
    ├── anti-patterns.md      # Bad vs. good code pairs
    └── examples.md           # Canonical snippets
```

---

## Usage

1. Install the skill as shown above.
2. Ask your coding agent to work on an Android task in Kotlin or Compose.
3. The agent reads `SKILL.md`, runs the pre-flight checks against your project's build files, and opens only the references the task needs.

The scripts run from your Android project root:

```bash
# Run lint, ktlint, and unit tests
/path/to/android-engineering-standards/scripts/verify.sh

# Check native libraries for 16 KB page-size support
/path/to/android-engineering-standards/scripts/check_elf_alignment.sh app/build/outputs/apk/release/app-release.apk

# Summarise Compose compiler stability reports (enable reportsDestination first)
python3 /path/to/android-engineering-standards/scripts/compose_stability_report.py build/compose_compiler
```

---

## Validating the repository

```bash
python3 scripts/check_skill.py
```

This checks the frontmatter, semver version, `last_reviewed` age (180 days by default), that every reference is routed to from `SKILL.md`, that relative links resolve, and that every eval has pass/fail criteria. The same command runs in GitHub Actions.

---

## Contributing

1. Keep `SKILL.md` a router; put detail in `references/`.
2. Route every reference file from the `SKILL.md` table.
3. Add or update an eval for any new rule.
4. Update `version`, `last_reviewed`, and `CHANGELOG.md`.
5. Run `python3 scripts/check_skill.py` before opening a pull request.

---

## License

MIT. See [`LICENSE`](LICENSE).

---

## Contact

- Maintainer: Anirudh Mangalvedhe — [@anirudh3997](https://github.com/anirudh3997)
- Repository: [ai-android-engineering-standards](https://github.com/anirudh3997/ai-android-engineering-standards)
