# GDPR Chaser Setup for Claude Code

Complete setup for Claude Code in 3 minutes.

## Prerequisites

- Claude Code installed and accessible via terminal
- Python 3.9 or newer
- (Optional) Gmail or other email for automatic inbox checking

## Step 1: Clone the repo

```bash
git clone https://github.com/oidebrett/gdpr-chaser.git
cd gdpr-chaser

# Remember this path
pwd
```

## Step 2: Copy the skill to Claude

```bash
# Create Claude skills folder if it doesn't exist
mkdir -p ~/.claude/skills

# Copy the gdpr-chaser skill (replace /path/to with your actual path from Step 1)
cp -R /path/to/gdpr-chaser/skills/gdpr-chaser ~/.claude/skills/
```

## Step 3: Start Claude in the gdpr-chaser folder

```bash
cd /path/to/gdpr-chaser
claude
```

## Step 4: Connect your email (optional but recommended)

In the Claude chat:

```
Connect my Gmail
```

(Or Outlook, ProtonMail, etc. based on your provider.)

Claude asks for permission to read mail and create drafts. Grant it.

## Step 5: Test it

Ask Claude:

```
Check my email for data breaches
```

The first time, it asks for:
- Your full name
- Your country
- Email addresses companies know you by

That's it. Claude will now search your inbox for breach notices and draft GDPR requests.

## Common tasks

- **"Check my email for data breaches"** — Search for new breach notices and draft requests
- **"Show my GDPR dashboard"** — Display the dashboard with all requests and deadlines
- **"What is the status of my requests?"** — Get a summary of open requests
- **"Send the waiting letters"** — Confirm and send draft letters
- **"A company replied to request gdpr-xxxxxxxx"** — Record the reply and decide what to do

## Access the dashboard

Ask Claude:

```
Show my GDPR dashboard
```

Claude opens a local HTML page showing all your requests, deadlines, and time spent.

## Troubleshooting

### "Skill not recognized"

Claude may not have loaded the skill folder. Try:

```bash
# Exit Claude
exit

# Make sure the skill exists
ls ~/.claude/skills/gdpr-chaser/SKILL.md

# Restart Claude in the gdpr-chaser folder
cd /path/to/gdpr-chaser
claude
```

### "Can't find my email"

1. Make sure you connected your email: ask Claude to connect Gmail, Outlook, etc.
2. Check that Claude has read permission for your mailbox
3. The first sync can take 30 seconds

### "Python command not found in skill"

The skill runs commands in the gdpr-chaser folder. Make sure you:

1. Started Claude from the gdpr-chaser folder: `cd /path/to/gdpr-chaser && claude`
2. Python 3.9+ is installed: `python3 --version`

### General issues

Run the health check:

```bash
cd /path/to/gdpr-chaser
python3 gdpr_chaser.py status
```

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for more help.

## What happens next

1. **Claude finds breach notices** in your email
2. **It drafts a GDPR request** asking specific questions based on the breach
3. **You review the letter** in chat and approve before sending
4. **It starts the legal deadline clock** when you send
5. **It watches for replies** and tells you how to respond
6. **It escalates when companies are late** with reminders and formal complaints

You stay in control: nothing is sent or filed without your approval.

## View the dashboard outside Claude

If you want to see the dashboard in your browser without asking Claude:

```bash
cd /path/to/gdpr-chaser
python3 gdpr_chaser.py dashboard

# This prints a file:// link. Open it in your browser.
```

## Uninstall

To remove GDPR Chaser:

```bash
rm -r ~/.claude/skills/gdpr-chaser

# Optionally delete your data
rm -r ~/.gdpr-chaser/
```
