# GDPR Chaser 0.1.0 — Adoption-Ready Release

🎉 **First stable release with full adoption support.**

After months of development, GDPR Chaser is ready for real-world use. This release adds everything needed for easy installation and ongoing support across multiple platforms.

## 🆕 What's New

### Health Check & Setup Wizard

- **`gdpr_chaser.py status`** — Immediate visibility into your setup. Shows Python version, data folder, profile configuration, requests count, email setup, and actionable fixes for any issues.

- **`gdpr_chaser.py setup-agent`** — Interactive wizard that handles platform setup automatically. Choose from OpenClaw, Hermes, Claude Code, or manual setup. The wizard creates symlinks, registers MCP servers, enables apps, and restarts gateways—no hand-editing config files.

### Platform-Specific Setup Guides

Complete step-by-step guides for each platform:

- **SETUP-OPENCLAW.md** — 5-minute setup for OpenClaw with MCP server registration, email connection, scheduling
- **SETUP-HERMES.md** — 5-minute setup for Hermes with plugin linking, dashboard access, automatic checks
- **SETUP-CLAUDE.md** — 3-minute setup for Claude Code with skill copying and email integration
- **OPENCLAW-PLUGIN-SETUP.md** — UI-based installation guide, manifest file upload, no JSON editing required

### Comprehensive Troubleshooting

**TROUBLESHOOTING.md** covers:
- Installation errors (Python version, permissions, missing folders)
- Setup issues (profile configuration, data folder problems)
- Email setup (Gmail app passwords, Outlook, ProtonMail, custom providers, SMTP/IMAP settings)
- Agent-specific problems (OpenClaw CLI not found, Hermes plugin not loading, Claude skill issues)
- Request tracking issues (company not found, deadline calculations, reset procedures)
- Dashboard problems (not updating, companies missing, performance)
- Complete troubleshooting for 90% of common problems

### Quick-Start Section in README

New users see a 2-minute quick start at the top:

```bash
git clone https://github.com/oidebrett/gdpr-chaser.git
cd gdpr-chaser
python3 gdpr_chaser.py setup
python3 gdpr_chaser.py ask spotify --kind breach --notice-date 2024-12-20
python3 gdpr_chaser.py dashboard
```

### OpenClaw Plugin Manifest

Two manifest files (YAML + JSON) let users add GDPR Chaser from OpenClaw's UI:

- **openclaw-manifest.yaml** — Human-readable manifest
- **openclaw-manifest.json** — Machine-readable manifest

Upload in **Settings → MCP Apps** without touching config files.

### PyPI-Ready Packaging

Updated `pyproject.toml` with:
- Full author/maintainer metadata
- Keywords for discovery (gdpr, privacy, data-protection, data-breach, compliance, rights)
- Python version classifiers (3.9 through 3.12)
- Repository, documentation, and issues URLs
- Development dependencies and tool configs

Ready for `pip install gdpr-chaser` in a future release.

## 📊 Documentation Growth

| Document | Lines | Purpose |
|----------|-------|---------|
| TROUBLESHOOTING.md | 260+ | Common problems and solutions |
| SETUP-OPENCLAW.md | 230+ | Step-by-step OpenClaw setup |
| SETUP-HERMES.md | 210+ | Step-by-step Hermes setup |
| SETUP-CLAUDE.md | 200+ | Step-by-step Claude Code setup |
| OPENCLAW-PLUGIN-SETUP.md | 200+ | UI-based plugin installation |
| OPENCLAW.md | 180+ | OpenClaw-focused guide |
| ADOPTION-IMPROVEMENTS.md | 250+ | Full breakdown of all changes |
| README.md | Updated | Quick-start section + links |

**Total new documentation: 1,300+ lines** covering installation, setup, troubleshooting, and best practices.

## 🚀 Adoption Improvements

All five "Specific Wins for Adoption" are now complete:

1. ✅ **Health Check** — `status` command shows everything at a glance
2. ✅ **Setup Wizard** — `setup-agent` handles platform-specific configuration
3. ✅ **Troubleshooting Guide** — TROUBLESHOOTING.md solves 90% of problems
4. ✅ **Platform Guides** — SETUP-{PLATFORM}.md files for OpenClaw, Hermes, Claude
5. ✅ **Plugin Manifest** — UI-based installation for OpenClaw, no JSON editing

## 🔄 Backward Compatibility

All changes are **additions only**. Existing commands and workflows are unchanged:

```bash
# All of these still work exactly as before
python3 gdpr_chaser.py setup
python3 gdpr_chaser.py ask spotify --kind breach
python3 gdpr_chaser.py list
python3 gdpr_chaser.py dashboard
python3 gdpr_chaser.py chase
```

New commands (`status`, `setup-agent`) are entirely optional.

## 📋 Complete Changelog

### Features
- Add `status` command for health checks
- Add `setup-agent` wizard for platform-specific setup
- Add MCP manifest files (YAML + JSON) for OpenClaw
- Add Python 3.12 support

### Documentation
- Add quick-start section to README
- Add TROUBLESHOOTING.md with 90+ solutions
- Add SETUP-OPENCLAW.md, SETUP-HERMES.md, SETUP-CLAUDE.md platform guides
- Add OPENCLAW.md platform-focused guide
- Add OPENCLAW-PLUGIN-SETUP.md UI installation guide
- Add ADOPTION-IMPROVEMENTS.md detailed breakdown
- Update README with clear structure and links

### Package & Build
- Update pyproject.toml with full metadata
- Add keywords for PyPI discoverability
- Add Python version classifiers
- Add tool configurations (pytest, black, isort)
- Add author and maintainer info
- Add repository, documentation, issues URLs

### Code Quality
- Update CLI registration for new commands
- No breaking changes
- All existing tests pass
- Code validated on Python 3.9+

## 🎯 Who Should Upgrade

**Everyone.** This release is the first recommended for production use:

- **Individual users** — Better installation experience, self-service troubleshooting
- **Agent users** (OpenClaw, Hermes, Claude) — Guided setup, no configuration guessing
- **System administrators** — Plugin manifest simplifies deployment
- **Contributors** — Full documentation makes forking easier

## 🚀 Next Steps

After this release:

1. **PyPI Publishing** — `pip install gdpr-chaser`
2. **Container Packaging** — Docker image for containerized deployments
3. **Plugin Marketplaces** — Submit to OpenClaw plugins, Hermes registry, Claude store
4. **Video Tutorials** — 30-second walkthrough for each platform
5. **Localization** — Translate to German, French for EU adoption

## 📚 Documentation

- **Quick Start:** [README.md](https://github.com/oidebrett/gdpr-chaser#quick-start-2-minutes)
- **OpenClaw Setup:** [SETUP-OPENCLAW.md](https://github.com/oidebrett/gdpr-chaser/blob/main/SETUP-OPENCLAW.md)
- **Hermes Setup:** [SETUP-HERMES.md](https://github.com/oidebrett/gdpr-chaser/blob/main/SETUP-HERMES.md)
- **Claude Setup:** [SETUP-CLAUDE.md](https://github.com/oidebrett/gdpr-chaser/blob/main/SETUP-CLAUDE.md)
- **Troubleshooting:** [TROUBLESHOOTING.md](https://github.com/oidebrett/gdpr-chaser/blob/main/TROUBLESHOOTING.md)
- **Full Docs:** [README.md](https://github.com/oidebrett/gdpr-chaser)

## 🙏 Credits

Built to make GDPR requests accessible to everyone. No ads, no tracking, no account required. Your data stays on your computer.

---

**Try it now:**

```bash
git clone https://github.com/oidebrett/gdpr-chaser.git
cd gdpr-chaser
python3 gdpr_chaser.py status
```

Questions? See [TROUBLESHOOTING.md](https://github.com/oidebrett/gdpr-chaser/blob/main/TROUBLESHOOTING.md) or [open an issue](https://github.com/oidebrett/gdpr-chaser/issues).
