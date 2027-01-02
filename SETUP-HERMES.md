# GDPR Chaser Setup for Hermes

Complete setup for Hermes Agent in 5 minutes.

## Prerequisites

- Hermes installed and running
- Python 3.9 or newer
- (Optional) Gmail or other email for automatic inbox checking

## Step 1: Clone the repo

```bash
git clone https://github.com/oidebrett/gdpr-chaser.git
cd gdpr-chaser

# Remember this path; you'll use it below
pwd
```

## Step 2: Link as a Hermes plugin

```bash
# Create plugins folder if it doesn't exist
mkdir -p ~/.hermes/plugins

# Link gdpr-chaser (replace /path/to with your actual path from Step 1)
ln -s /path/to/gdpr-chaser ~/.hermes/plugins/gdpr-chaser
```

If the symlink fails with "Permission denied", use:

```bash
sudo mkdir -p ~/.hermes/plugins
sudo ln -s /path/to/gdpr-chaser ~/.hermes/plugins/gdpr-chaser
```

## Step 3: Enable the plugin in Hermes

```bash
# Tell Hermes where to find the tool
hermes config set skills.config.gdpr_chaser.path "/path/to/gdpr-chaser"

# Enable the plugin
hermes plugins enable gdpr-chaser

# Restart Hermes to load it
hermes gateway restart
```

## Step 4: Connect your email (optional but recommended)

In the Hermes desktop app:

1. Open **Settings → Connections**
2. Add Gmail, Outlook, ProtonMail, or another email provider
3. Give Hermes permission to read mail and create drafts

This lets Hermes automatically find breach notices in your inbox and create draft letters.

## Step 5: Test it

In a Hermes chat:

```
Check my email for data breaches
```

The first time, it asks for:
- Your full name
- Your country
- Email addresses companies know you by

That's it. Hermes will now search your inbox for breach notices and draft GDPR requests.

## Schedule automatic checks

To run a weekly check every Monday at 9 AM:

```bash
hermes cron create "0 9 * * 1" "Run the weekly check in the gdpr-chaser skill and tell me what needs my approval." --skill gdpr-chaser:gdpr-chaser
```

This creates an automatic task. Hermes runs it, finds breach notices, drafts responses, and tells you what needs approval.

## Access the dashboard

In a Hermes chat, ask:

```
Show my GDPR dashboard
```

The dashboard appears in the Hermes sidebar and updates whenever you run a command.

## Troubleshooting

### "Plugin not found"

The symlink didn't work. Check:

```bash
ls -la ~/.hermes/plugins/gdpr-chaser
```

If it doesn't exist, create it manually. Then run:

```bash
hermes plugins enable gdpr-chaser
hermes gateway restart
```

### "Skill not recognized"

Run:

```bash
hermes plugins list
hermes plugins rescan
hermes plugins enable gdpr-chaser
hermes gateway restart
```

### "Can't find my email"

1. Check your email is connected: **Settings → Connections**
2. Make sure Hermes has read permission for your mailbox
3. Wait 30 seconds after connecting (first sync can be slow)

### General issues

Run the health check:

```bash
python3 /path/to/gdpr-chaser/gdpr_chaser.py status
```

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for more help.

## What happens next

1. **Hermes finds breach notices** in your inbox
2. **It drafts a GDPR request** asking specific questions based on the breach
3. **You review the letter** in chat and approve before sending
4. **It starts the legal deadline clock** when you send
5. **It watches for replies** and tells you how to respond
6. **It escalates when companies are late** with reminders and formal complaints

You stay in control: nothing is sent or filed without your approval.

## Uninstall

To remove GDPR Chaser:

```bash
hermes plugins disable gdpr-chaser
rm ~/.hermes/plugins/gdpr-chaser
hermes gateway restart

# Optionally delete your data
rm -r ~/.gdpr-chaser/
```
