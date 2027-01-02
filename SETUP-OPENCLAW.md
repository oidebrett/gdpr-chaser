# GDPR Chaser Setup for OpenClaw

Complete setup for OpenClaw in 5 minutes.

## Prerequisites

- OpenClaw installed and running
- Python 3.9 or newer on the same computer
- (Optional) Gmail or other email for automatic inbox checking

## Step 1: Clone the repo

```bash
git clone https://github.com/oidebrett/gdpr-chaser.git
cd gdpr-chaser

# Remember this path; you'll need it below
pwd
```

## Step 2: Add the MCP server to OpenClaw

Replace `/path/to/gdpr-chaser` with the path from Step 1.

```bash
openclaw mcp add gdpr-chaser --command python3 --arg /path/to/gdpr-chaser/gdpr_chaser.py --arg mcp
```

If you don't have the `openclaw` CLI, install OpenClaw first: [docs.openclaw.ai/install](https://docs.openclaw.ai/install)

## Step 3: Enable MCP apps in OpenClaw

```bash
openclaw config set mcp.apps.enabled true --strict-json
```

## Step 4: Restart the OpenClaw gateway

```bash
openclaw gateway restart
```

Or restart from OpenClaw Settings → Gateway.

## Step 5: Connect your email (optional but recommended)

In OpenClaw, ask:

```
Connect my Gmail
```

(Or Outlook, ProtonMail, etc. based on your provider.)

OpenClaw asks for permission to read mail and create drafts. Grant it.

## Step 6: Test it

In OpenClaw, ask:

```
Check my email for data breaches
```

The first time, it asks for:
- Your full name
- Your country
- Email addresses companies know you by

That's it. OpenClaw will now search your inbox for breach notices and draft GDPR requests.

## Common tasks

- **"Check my email for data breaches"** — Search for new breach notices and draft requests
- **"Show my GDPR dashboard"** — Display the dashboard with all requests and deadlines
- **"What is the status of my requests?"** — Get a summary of open requests
- **"Send the waiting letters"** — Confirm and send draft letters
- **"A company replied to request gdpr-xxxxxxxx"** — Record the reply and decide what to do

## Access the dashboard

Ask OpenClaw:

```
Show my GDPR dashboard
```

The dashboard displays inline in OpenClaw, showing all your requests, deadlines, and time spent.

## Troubleshooting

### "openclaw CLI not found"

The `openclaw` command is not in your PATH. Either:

1. Install OpenClaw properly and add it to PATH, or
2. Use the full path to the OpenClaw binary:

```bash
/path/to/openclaw status
/path/to/openclaw mcp add gdpr-chaser ...
```

### "MCP server not found in OpenClaw"

The MCP server wasn't registered correctly. Try:

1. Check the path is correct:
   ```bash
   ls /path/to/gdpr-chaser/gdpr_chaser.py
   ```

2. Re-add it:
   ```bash
   openclaw mcp remove gdpr-chaser
   openclaw mcp add gdpr-chaser --command python3 --arg /path/to/gdpr-chaser/gdpr_chaser.py --arg mcp
   ```

3. Restart:
   ```bash
   openclaw gateway restart
   ```

### "MCP apps disabled"

Make sure you ran Step 3:

```bash
openclaw config set mcp.apps.enabled true --strict-json
openclaw gateway restart
```

### "Can't find my email"

1. Make sure you connected your email: ask OpenClaw to connect Gmail, Outlook, etc.
2. Check that OpenClaw has read permission for your mailbox
3. The first sync can take 30 seconds

### General issues

Run the health check:

```bash
cd /path/to/gdpr-chaser
python3 gdpr_chaser.py status
```

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for more help.

## What happens next

1. **OpenClaw finds breach notices** in your email
2. **It drafts a GDPR request** asking specific questions based on the breach
3. **You review the letter** in chat and approve before sending
4. **It starts the legal deadline clock** when you send
5. **It watches for replies** and tells you how to respond
6. **It escalates when companies are late** with reminders and formal complaints

You stay in control: nothing is sent or filed without your approval.

## Automatic weekly checks

Create a scheduled task in your system or use OpenClaw automations (if available):

```bash
# Example: run weekly check every Monday at 9 AM
# (Exact syntax depends on your system scheduler)
0 9 * * 1 python3 /path/to/gdpr-chaser/gdpr_chaser.py chase
```

## View the dashboard outside OpenClaw

If you want to see the dashboard in your browser without asking OpenClaw:

```bash
cd /path/to/gdpr-chaser
python3 gdpr_chaser.py dashboard

# This prints a file:// link. Open it in your browser.
```

## Uninstall

To remove GDPR Chaser from OpenClaw:

```bash
openclaw mcp remove gdpr-chaser
openclaw gateway restart

# Optionally delete your data
rm -r ~/.gdpr-chaser/
```
