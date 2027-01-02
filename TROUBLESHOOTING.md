# Troubleshooting GDPR Chaser

Use `python3 gdpr_chaser.py status` to check what is working.

## Installation

### "Python command not found"

**On macOS or Linux:**
You need Python 3.9 or newer installed.

```bash
# Check your current version
python3 --version

# If python3 doesn't exist, install it:
# macOS with Homebrew
brew install python3

# Ubuntu/Debian
sudo apt install python3

# Fedora/RHEL
sudo dnf install python3
```

**On Windows:**
In PowerShell or Command Prompt, type `py` instead of `python3`:

```bash
py gdpr_chaser.py setup
```

### "Permission denied" on symlink (Hermes setup)

The symlink in `~/.hermes/plugins` failed.

```bash
# Try with sudo
sudo mkdir -p ~/.hermes/plugins
sudo ln -s /path/to/gdpr-chaser ~/.hermes/plugins/gdpr-chaser

# Or use the setup-agent wizard which handles this
python3 gdpr_chaser.py setup-agent --for hermes
```

### "ModuleNotFoundError: No module named 'gdpr_chaser'"

You're running it from the wrong folder, or it wasn't cloned correctly.

```bash
# Check you are in the right folder
cd /path/to/gdpr-chaser
ls gdpr_chaser.py src/

# If files are missing, clone again
git clone https://github.com/oidebrett/gdpr-chaser.git
cd gdpr-chaser
python3 gdpr_chaser.py setup
```

## Setup & First Run

### "Say where you live: --country Ireland"

The setup didn't save your details. Run it again:

```bash
python3 gdpr_chaser.py setup
```

You'll be prompted for your name, email, and country. For Germany, also your Land (e.g. Bayern).

### Data folder not found

By default, records go in `~/.gdpr-chaser`. This folder didn't exist, so setup failed.

The `setup` command creates it. If it fails, check folder permissions:

```bash
ls -la ~/.gdpr-chaser
```

If it doesn't exist, create it manually:

```bash
mkdir -p ~/.gdpr-chaser
python3 gdpr_chaser.py setup
```

### Change where records are stored

Set the `GDPR_CHASER_HOME` environment variable:

```bash
export GDPR_CHASER_HOME=/my/custom/path
python3 gdpr_chaser.py list
```

This path will be used for all subsequent commands in that terminal.

## Email Setup

### "No email is waiting to go"

There are no drafts ready to send, or you already sent them all.

Create a request first:

```bash
python3 gdpr_chaser.py ask spotify --kind breach --notice-date 2024-12-20
```

Then send it:

```bash
python3 gdpr_chaser.py send
```

### Email auth failed

The app password or email settings are wrong. The tool will ask for the password each time, so try again with the correct one.

For **Gmail**, use an [app password](https://myaccount.google.com/apppasswords), not your regular password. The account must have 2-step verification enabled.

For **Outlook/Microsoft 365**, use an [app password](https://account.microsoft.com/account/manage-my-microsoft-account).

For **ProtonMail**, generate an [app-specific password](https://mail.proton.me/u/0/settings/account?tab=security).

If your email provider isn't recognized, set these environment variables:

```bash
export GDPR_CHASER_SMTP_HOST=smtp.example.com
export GDPR_CHASER_SMTP_PORT=587
export GDPR_CHASER_IMAP_HOST=imap.example.com
export GDPR_CHASER_IMAP_PORT=993
export GDPR_CHASER_MAIL_USER=your.email@example.com
python3 gdpr_chaser.py send
```

### Slow email checks

Reading mail with `inbox` or `draft-gmail` can be slow on large mailboxes. The tool searches only recent mail by default.

To speed it up, limit the search to recent weeks:

```bash
# Search the last 2 weeks instead of the default
python3 gdpr_chaser.py inbox --days 14
```

## Agent Setup

### OpenClaw: "openclaw CLI not found"

OpenClaw is not installed or not in your PATH.

Install it, or provide the full path:

```bash
/path/to/openclaw status
```

Then run:

```bash
python3 gdpr_chaser.py setup-agent --for openclaw
```

### Hermes: Skill doesn't appear

The plugin wasn't linked or enabled properly.

1. Check the symlink exists:
   ```bash
   ls -la ~/.hermes/plugins/gdpr-chaser
   ```

2. Enable it:
   ```bash
   hermes plugins enable gdpr-chaser
   ```

3. Restart Hermes:
   ```bash
   hermes gateway restart
   ```

### Claude Code: Skill not recognized

Skills are stored in `~/.claude/skills`. If you copied the skill folder, make sure the path is correct:

```bash
ls -la ~/.claude/skills/gdpr-chaser/SKILL.md
```

If it's missing, copy it again:

```bash
cp -R /path/to/gdpr-chaser/skills/gdpr-chaser ~/.claude/skills/
```

Then start `claude` in the gdpr-chaser folder:

```bash
cd /path/to/gdpr-chaser
claude
```

### Agent can't run commands

Make sure the agent has permission to run shell commands and can access the gdpr-chaser folder.

Test it manually:

```bash
python3 /path/to/gdpr-chaser/gdpr_chaser.py list
```

If that works, the agent just needs the same command path and permissions.

## Requests & Tracking

### "No open requests"

You haven't asked any companies yet.

Create a breach request:

```bash
python3 gdpr_chaser.py ask spotify --kind breach --notice-date 2024-12-20
```

Or list all requests, including closed ones:

```bash
python3 gdpr_chaser.py list --all
```

### Company not found

It's not on the built-in list. Add it:

```bash
# Look up the privacy policy on their website
python3 gdpr_chaser.py add "My Company" --email privacy@example.com
```

Then create the request:

```bash
python3 gdpr_chaser.py ask "My Company" --kind breach --notice-date 2024-12-20
```

### "ask" refuses to run: "already an open request to this company"

You already have an open request to that company.

Check the status:

```bash
python3 gdpr_chaser.py list
```

Or force a second request (same company, new concern):

```bash
python3 gdpr_chaser.py ask spotify --kind access --again
```

### Deadline is wrong

Deadlines are calendar days, not business days, and do not skip public holidays in most regions.

If a company had extra time (you gave them ID, or they asked for extension), resume the clock:

```bash
python3 gdpr_chaser.py resume gdpr-xxxxxxxx --date 2024-12-25
```

This starts the 30-day clock from that date instead.

## Dashboard

### "Open the dashboard: file:///..."

The dashboard is a local HTML file on your computer. Open it in a browser by copying the full `file://` link.

If the link doesn't work, try opening it directly:

```bash
# Find the dashboard
ls ~/.gdpr-chaser/*.html

# Open in your browser (replace with your actual file path)
open ~/.gdpr-chaser/index.html     # macOS
xdg-open ~/.gdpr-chaser/index.html # Linux
start %USERPROFILE%\.gdpr-chaser\index.html # Windows
```

### Dashboard not updating

The dashboard is only updated when a command runs.

After you make a change (send a letter, record a reply), run:

```bash
python3 gdpr_chaser.py dashboard
```

This refreshes the file and prints the new path.

### Company not appearing on dashboard

It has to be in `list --all` first. Check:

```bash
python3 gdpr_chaser.py list --all
```

If it doesn't show, create the request again:

```bash
python3 gdpr_chaser.py ask "Company Name" --kind breach --notice-date 2024-12-20
```

## Resetting & Cleanup

### Reset all requests

This clears every request and drafts the open ones again. It is useful if you need to start over.

```bash
python3 gdpr_chaser.py reset --yes
```

A backup is created in `~/.gdpr-chaser/backup/`.

### Remove all data

Delete the data folder:

```bash
rm -r ~/.gdpr-chaser/
```

This removes everything: your details, requests, and records.

If you set `GDPR_CHASER_HOME`, remove that folder instead.

## Getting Help

Run the status check first:

```bash
python3 gdpr_chaser.py status
```

This shows Python version, data folder, your details, and email settings.

For more detailed help:

```bash
python3 gdpr_chaser.py help          # Show the menu
python3 gdpr_chaser.py ask --help    # Help for a specific command
```

For bugs and feature requests, visit the [project on GitHub](https://github.com/oidebrett/gdpr-chaser/issues).
