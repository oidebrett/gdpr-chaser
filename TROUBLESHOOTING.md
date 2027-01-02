# Troubleshooting

Start with `python3 gdpr_chaser.py status`. It shows what is set up and what is missing, and changes nothing. On Windows, type `py` instead of `python3`.

## Installing

| What you see | What to do |
|---|---|
| `python3: command not found` | Install Python 3.9 or newer from [python.org](https://www.python.org/downloads/) or your package manager. |
| `can't open file 'gdpr_chaser.py'` | Go to the project folder first: `cd gdpr-chaser`. |
| `Tell the tool who you are first` | Run `python3 gdpr_chaser.py setup`. |
| `Another run is still working` | Wait for the other command to finish, then try again. |

## Setting up an agent

`setup-agent` stops at the first step that fails and says which one. You can run it again once the cause is fixed.

| What you see | What to do |
|---|---|
| `The "hermes" command was not found` (or `openclaw`) | Install the agent, or open a terminal where that command works. |
| `is already there and is not a link` | You have a separate copy of the plugin there. Move it away, then run `setup-agent` again. |
| The link fails on Windows | Windows needs Developer Mode, or a terminal run as administrator, to make links. |
| The page is not in Hermes | In the desktop app, open **Capabilities → Plugins**, choose **Rescan** and switch **GDPR Chaser** on. |
| The Hermes page says it needs a newer backend | Restart the Hermes **dashboard** process, not only the gateway. |
| Claude Code does not know the skill | Start `claude` again, in the project folder. |
| OpenClaw does not draw the dashboard | Check `openclaw config get mcp.apps.enabled`, then restart the gateway. |
| The agent cannot find your email | Connect your mailbox to the agent itself. This tool does not do that for you. |

## Requests

| What you see | What to do |
|---|---|
| `There is no contact on file` | Find the address in the company's privacy policy, then `add "COMPANY" --email ADDRESS`. |
| `You already have an open request of this kind` | Use that one: `list` shows it. |
| `You asked ... the same thing on ...` | If something new has happened, add `--again`. |
| You gave the company the ID or details it asked for | Run `resume REF --date YYYY-MM-DD`. The deadline counts from that day. |
| The dashboard looks out of date | Run `dashboard` again and open the link it prints. |

## Sending from your own mailbox

You never need this: `page` opens each letter in your own email.

| What you see | What to do |
|---|---|
| `Could not sign in` | Most providers need an **app password**, not your normal one. |
| `The SMTP server for ... is not known` | Set the servers listed under [Sending and reading mail](README.md#sending-and-reading-mail). |

## Your records

They are in `.gdpr-chaser` in your home folder, or in the folder named by `GDPR_CHASER_HOME`. If the tool says they cannot be read, the copy from one step earlier is `state.bak` in the same folder.

Still stuck? [Open an issue](https://github.com/oidebrett/gdpr-chaser/issues). Issues are public, so leave out your name, email addresses and letters.
