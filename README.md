# android-engineering-standards

An Android engineering skill for AI coding agents. It covers Kotlin, Jetpack Compose, architecture, Room migrations, stability, performance, security, accessibility, 16 KB page sizes, Play policy, and AI integration.

`SKILL.md` is a router. An agent reads the short entry point, then opens only the reference files the task needs.

**Verified against:** targetSdk 36, Kotlin 2.x, Compose compiler 2.x — last reviewed 2026-12-21. Android and Play requirements change on a schedule; verify current versions and deadlines before relying on them.

Generated with AI assistance and reviewed by Anirudh Mangalvedhe.

---

## What's inside

- **Skill router** (`SKILL.md`) — when to use, pre-flight checks, non-negotiables, and a task-to-reference table
- **18 reference files** covering architecture, navigation, adaptive UI, Kotlin/Compose, Gradle, KMP, networking, testing, performance, stability, security, accessibility, 16 KB page sizes, Data Safety, AI integration, release, bad/good code pairs, and canonical snippets
- **4 verification scripts** — Gradle gates, ELF alignment check, Compose stability report parser, and a repo validator
- **21 behavioural evals** with pass/fail criteria, the references each should load, a run protocol, and a scoring table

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

Other agents: clone into your agent's skills directory, or copy `SKILL.md`, `references/`, and `scripts/` (keep the executable bits) wherever your agent reads skills from. The scripts are referenced by path from `SKILL.md`, so they must sit next to it.

---

## Repository layout

```text
android-engineering-standards/
├── SKILL.md                  # Router, pre-flight, non-negotiables, reference index
├── README.md
├── CHANGELOG.md
├── LICENSE                   # MIT
├── evals.md                  # 21 behaviour checks with pass/fail criteria, protocol, and scoring
├── scripts/
│   ├── verify.sh             # Gradle gates: detects format, lint, and unit-test tasks
│   ├── check_elf_alignment.sh# 16 KB page-size check for .so files and APKs
│   ├── compose_stability_report.py  # Summarise Compose compiler stability reports
│   └── check_skill.py        # Validate frontmatter, routing, links, evals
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
    ├── quality-release.md    # Review, release, targetSdk checklist, dated Play policy facts
    ├── anti-patterns.md      # Bad vs. good code pairs
    └── examples.md           # Canonical snippets
```

---

## Usage

1. Install the skill as shown above.
2. Ask your coding agent to work on an Android task in Kotlin or Compose.
3. The agent reads `SKILL.md`, runs the pre-flight checks against your project's build files, and opens only the references the task needs.

The scripts live in the skill directory and run from your Android project root. Always call them by their full skill path (`${CLAUDE_SKILL_DIR}` in Claude Code), never by a project-relative `scripts/...` path, so a project file with the same name is never run by mistake:

```bash
SKILL_DIR=~/.claude/skills/android-engineering-standards   # or your agent's skills path

# Run the format/static-analysis, lint, and unit-test tasks the project has (prints what it skipped)
bash "$SKILL_DIR/scripts/verify.sh"

# Check 64-bit native libraries for 16 KB page-size support (APK, AAB, or a directory of .so files)
bash "$SKILL_DIR/scripts/check_elf_alignment.sh" app/build/outputs/apk/release/app-release.apk

# Summarise Compose compiler stability reports (enable reportsDestination and build first);
# searches **/build/compose_compiler under the current directory
python3 "$SKILL_DIR/scripts/compose_stability_report.py" --fail-on-unstable
```

`verify.sh` runs the project's own Gradle build, which executes the project's code (wrapper, plugins, build logic). Only run it in a repository you trust, or after checking `gradle/wrapper/gradle-wrapper.properties` (`distributionUrl` on `https://services.gradle.org/` with a `distributionSha256Sum`).

On Windows, run the scripts from Git Bash or WSL.

---

## Validating the repository

```bash
python3 scripts/check_skill.py
```

This checks:
- the frontmatter: required keys, semver version, and a `last_reviewed` that is neither in the future nor older than 180 days by default;
- that every reference is routed from the `SKILL.md` table, and that every `references/...` path mentioned anywhere exists;
- that relative links, including links with anchors, resolve in `SKILL.md`, `README.md`, `evals.md`, and `references/`;
- that the scripts named in `SKILL.md` exist and are executable;
- that evals are numbered in sequence and each has Reference, Prompt, Pass, and Fail lines;
- that the README counts and the `CHANGELOG.md` version match.

Optionally also run the reference validator: `uvx --from skills-ref agentskills validate .` (the folder must be named `android-engineering-standards`).

---

## Contributing

1. Keep `SKILL.md` a router; put detail in `references/`.
2. Route every reference file from the `SKILL.md` table.
3. Add or update an eval for any new rule.
4. Update `metadata.version`, `metadata.last_reviewed`, the README review date, and `CHANGELOG.md`.
5. When Play or platform rules change, update the policy table in `references/quality-release.md` (requirement, as-of date, source URL) and `last_reviewed` together; other files link to that table instead of repeating dates.
6. Run `python3 scripts/check_skill.py` before opening a pull request.

---

## License

MIT. See [`LICENSE`](LICENSE).

---

## Contact

- Maintainer: Anirudh Mangalvedhe — [@anirudh3997](https://github.com/anirudh3997)
- Repository: [ai-android-engineering-standards](https://github.com/anirudh3997/ai-android-engineering-standards)
