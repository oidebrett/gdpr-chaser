# GDPR Chaser for OpenClaw

This page tells OpenClaw how to use GDPR Chaser.

## What it does

GDPR Chaser helps you exercise your data rights under GDPR and similar laws. It:

- Reads your inbox for data breach notices
- Writes GDPR requests (access, erasure, portability, etc.)
- Tracks legal deadlines automatically
- Chases companies when they are late
- Prepares complaints to your data protection authority

All data stays on your computer. Nothing is sent to any server except your emails and the company's address from its privacy policy.

## Installation

### Quick start (2 minutes)

You need Python 3.9 or newer on the same computer as OpenClaw.

```bash
# 1. Clone the repo (or download ZIP from GitHub)
git clone https://github.com/oidebrett/gdpr-chaser.git
cd gdpr-chaser

# 2. Run the setup wizard
python3 gdpr_chaser.py setup-agent --for openclaw

# Follow the steps to add the MCP server and enable it in OpenClaw.

# 3. Restart OpenClaw gateway
openclaw gateway restart
```

### Manual setup

If the wizard doesn't work, set it up manually:

```bash
# Remember the full path to gdpr-chaser
pwd  # prints /path/to/gdpr-chaser

# Add the MCP server (use the path from above)
openclaw mcp add gdpr-chaser --command python3 --arg /path/to/gdpr-chaser/gdpr_chaser.py --arg mcp

# Enable MCP apps (if not already done)
openclaw config set mcp.apps.enabled true --strict-json

# Restart the gateway
openclaw gateway restart
```

## Usage in OpenClaw

### First time

1. Finish the setup above.
2. In OpenClaw, ask: **"Check my email for data breaches"** or **"Show my GDPR dashboard"**
3. The skill asks for your name, country, and email addresses companies know you by.
4. It searches your inbox for breach notices and drafts requests for each one.

### Common tasks

- **"Check my email for data breaches"** — Search for new breach notices and draft requests
- **"Show my GDPR dashboard"** — Display where all your requests stand, deadlines, and time spent
- **"What is the status of my requests?"** — Get a text summary of open requests
- **"Send the waiting letters"** — Confirm and send the draft letters
- **"A company replied to request gdpr-xxxxxxxx"** — Record the reply and decide what to do next

### Email access

GDPR Chaser reads your mailbox to find replies and breach notices. It never sends anything unless you explicitly ask.

To connect your email:

1. In OpenClaw, ask: **"Connect my Gmail"** (or Outlook, ProtonMail, etc.)
2. Give it permission to read mail and create drafts
3. GDPR Chaser will use the same connection

If you don't give email access, you can still use the tool—just copy and paste the company's replies in chat, and the tool will draft your answers.

### Creating requests without a breach email

If you want to ask a company directly (not because of a breach):

```
"Start a GDPR access request to Spotify. I want to know what data they hold about me."
```

The skill will draft the letter and save it for you to review and send.

### Scheduled checks

To run a weekly check automatically:

```bash
# Create a scheduled task (example runs every Monday at 9 AM)
hermes cron create "0 9 * * 1" "Run the weekly check in the gdpr-chaser skill and tell me what needs my approval." --skill gdpr-chaser:gdpr-chaser
```

This requires Hermes, not OpenClaw. For OpenClaw, create a separate automation in your external scheduler.

## What stays on your computer

All your data—name, email addresses, requests, letters, and responses—stays in `~/.gdpr-chaser` on your machine.

The tool is read-only for email: it only searches and reads, never sends without your permission.

## Limits

- This is not legal advice. Read the [policy](policy.md).
- Letters are in English only.
- Company contacts may go out of date. Run `python3 gdpr_chaser.py update-list` every few months to refresh.
- Public holiday handling varies by region (see [sources](docs/sources.md)).

## Troubleshooting

Run the health check:

```bash
python3 gdpr_chaser.py status
```

This shows Python version, data folder, your details, and email setup.

For common problems, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

For bugs or feature requests, visit [GitHub issues](https://github.com/oidebrett/gdpr-chaser/issues).

## Next steps

- Read your data protection authority's guidance on data rights (link provided after setup).
- Keep records of what you sent and when (the tool does this for you).
- Politely but firmly chase late companies—most respond when pushed.
- File complaints if a company doesn't answer within the legal deadline. Your authority will help.
