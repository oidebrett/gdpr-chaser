# Installing GDPR Chaser in OpenClaw from the UI

This guide explains how to add GDPR Chaser to OpenClaw using the UI, instead of hand-editing configuration files.

## Quick Method: Using the Setup Wizard

The easiest way:

```bash
python3 gdpr_chaser.py setup-agent --for openclaw
```

The wizard automatically:
1. Detects the gdpr-chaser path
2. Adds the MCP server to OpenClaw
3. Enables MCP apps
4. Restarts the gateway
5. Tells you the next steps

**Done.** Skip to "First Use" below.

## Manual Method: UI-Based Installation

If the wizard doesn't work for your setup, add it through OpenClaw's UI:

### Step 1: Clone the repository (if you haven't)

```bash
git clone https://github.com/oidebrett/gdpr-chaser.git
cd gdpr-chaser
pwd  # copy this path
```

### Step 2: Open OpenClaw Settings

In OpenClaw, go to **Settings → MCP Apps** (or **Settings → Integrations** in some versions).

### Step 3: Add New MCP Server

Click **"Add MCP Server"** or **"Add Custom Integration"**.

You should see an option to upload a manifest file or enter configuration manually.

#### Option A: Upload the manifest (preferred)

1. Click **"Upload Manifest"**
2. Select `openclaw-manifest.yaml` or `openclaw-manifest.json` from the gdpr-chaser folder
3. When prompted for the path, enter the full path where you cloned gdpr-chaser (from Step 1)
4. Click **"Add"**

#### Option B: Enter manually (if no upload option)

If OpenClaw doesn't have an upload feature, enter:

- **Name:** `gdpr-chaser`
- **Type:** `MCP Server` or `Custom Command`
- **Command:** `python3`
- **Arguments:** `/path/to/gdpr-chaser/gdpr_chaser.py mcp`
  (Replace `/path/to/gdpr-chaser` with your actual path from Step 1)
- **Working Directory:** `/path/to/gdpr-chaser`

### Step 4: Enable MCP Apps (if needed)

If MCP apps aren't enabled yet:

1. Go to **Settings → General** or **Settings → Advanced**
2. Find **"Enable MCP Apps"** or **"Enable MCP Integrations"**
3. Toggle it **ON**

### Step 5: Restart OpenClaw

Click **"Restart Gateway"** or restart OpenClaw completely:

```bash
openclaw gateway restart
```

### Step 6: Verify It Works

In OpenClaw chat, ask:

```
Show my GDPR dashboard
```

If it works, you should see an empty dashboard (or "no requests yet"). If not, see "Troubleshooting" below.

## First Use

Once installed, you can use GDPR Chaser in OpenClaw chat:

### Initial Setup

Ask OpenClaw:

```
Check my email for data breaches
```

The first time, it asks for:
- Your full name
- Your country
- Email addresses companies know you by

### Common Tasks

- **"Check my email for data breaches"** — Search for breach notices and draft requests
- **"Show my GDPR dashboard"** — Display where all requests stand
- **"What is the status of my GDPR requests?"** — Get a summary
- **"A company replied to request gdpr-xxxxxxxx"** — Record the reply

## Troubleshooting

### "MCP server not found"

The path might be wrong or the manifest didn't load correctly.

1. Check the path exists:
   ```bash
   ls /your/path/to/gdpr-chaser/gdpr_chaser.py
   ```

2. Re-add the server with the correct path

3. Restart gateway:
   ```bash
   openclaw gateway restart
   ```

### "MCP apps disabled" error

Enable them:

```bash
openclaw config set mcp.apps.enabled true --strict-json
openclaw gateway restart
```

### "Python command not found"

Make sure Python 3.9+ is in your PATH:

```bash
python3 --version
```

If it's not found, use the full path to Python in the OpenClaw settings:

- **Command:** `/usr/bin/python3` (or wherever Python is installed)
- **Arguments:** `/path/to/gdpr-chaser/gdpr_chaser.py mcp`

### "No response from MCP server"

The MCP server may have failed to start. Check:

1. Run it manually to see errors:
   ```bash
   python3 /path/to/gdpr-chaser/gdpr_chaser.py mcp
   ```

2. Look for error messages

3. See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for common issues

### Gateway won't restart

Try:

```bash
openclaw gateway restart
```

If that hangs, force-restart OpenClaw:
- Close all OpenClaw windows
- Kill any running processes: `killall openclaw` or `killall python3`
- Reopen OpenClaw

## Manifest Files

Two manifest files are included:

- **openclaw-manifest.yaml** — YAML format (easier to read and edit)
- **openclaw-manifest.json** — JSON format (for systems that require JSON)

Both contain the same information. Use whichever OpenClaw accepts.

## Updating GDPR Chaser

When a new version is released:

```bash
cd /path/to/gdpr-chaser
git pull
openclaw gateway restart
```

That's it. OpenClaw will use the updated version.

## Uninstalling

To remove GDPR Chaser from OpenClaw:

1. Go to **Settings → MCP Apps**
2. Find **"gdpr-chaser"**
3. Click **"Remove"** or **"Disable"**
4. Restart gateway: `openclaw gateway restart`

Your data in `~/.gdpr-chaser` is not deleted. To remove it:

```bash
rm -r ~/.gdpr-chaser/
```

## Advanced: Scheduling Automatic Checks

If OpenClaw supports automations/cron, you can schedule weekly checks:

1. Go to **Settings → Automations** (or similar)
2. Create a new automation with:
   - **Schedule:** Every Monday at 9 AM (cron: `0 9 * * 1`)
   - **Action:** Run `python3 /path/to/gdpr-chaser/gdpr_chaser.py chase`
   - **Notify:** Tell you the results

This automatically finds companies that are overdue and drafts reminders.

## Getting Help

- **Troubleshooting:** See [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- **Setup Guide:** See [SETUP-OPENCLAW.md](SETUP-OPENCLAW.md)
- **Full Docs:** See [README.md](README.md)
- **Report a bug:** [GitHub Issues](https://github.com/oidebrett/gdpr-chaser/issues)
