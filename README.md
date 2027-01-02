# GDPR Chaser

You got the email: "We have experienced a security incident." It does not say what they know about you, what was taken, or what it means for you.

You have the right to ask, and they have one month to answer. Most people never ask, and many companies count on that. This tool asks for you, counts the days, and does not let it drop.

Python only, no dependencies, no account. Your details and records stay on your computer.

![The dashboard, animated: OpenClaw, Hermes, Claude and Codex in a circle, passing a cap between them as the round goes through six tasks, beside 0.022 estimated full-time human jobs. Below it, ten letters on a route from To send to Closed. The companies are invented](docs/images/agent-round.gif)

*The companies and requests in these pictures are invented.*

## What it does

1. **Writes the request.** For a breach it asks up to 14 specific questions, each with the GDPR article it rests on, plus any of your own.
2. **Finds the contact.** About 2,700 companies are on the list, including the major platforms, credit agencies, ad-tech firms and 140 European data brokers.
3. **Finds your authority.** All 27 EU countries, Norway, Iceland, Liechtenstein and the UK, plus the 16 German Land authorities.
4. **Starts the clock** when you send, and works out the legal deadline.
5. **Answers the usual excuses:** send your passport, use our portal, pay a fee, we need more time, we have nothing on you.
6. **Steps up when they are late:** a reminder, a last letter, then a complaint to your authority with the timeline and every letter enclosed.

It never sends, files or answers anything unless you tell it to.

## See it work, without connecting your email

You do not have to give it access to your mailbox. You paste in what matters from the emails you get, and send the letters yourself.

![A Linux terminal: install, setup, a breach email, the letter it writes, a pasted reply and where the request stands](docs/images/terminal-linux.gif)

<details>
<summary><b>The same on Windows, in PowerShell</b></summary>

![Windows PowerShell: the same steps, with py instead of python3](docs/images/terminal-windows.gif)

</details>

*Real sessions with an invented person and company.*

**1. Get it and say who you are.** You need Python 3.9 or newer. No git? Use **Code → Download ZIP** at the top of this page.

```
git clone https://github.com/oidebrett/gdpr-chaser.git
cd gdpr-chaser
python3 gdpr_chaser.py setup
```

On Windows, type `py` instead of `python3`, in PowerShell or in Command Prompt. The rest is the same.

To check your setup at any time, run `python3 gdpr_chaser.py status`. If something does not work, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

**2. You got a breach email.** Add the company if it is not on the list, with the address from its privacy policy. Then paste the key sentence of the email:

```
python3 gdpr_chaser.py add Letterwyck --email privacy@letterwyck.example
python3 gdpr_chaser.py ask Letterwyck --notice-date 2026-12-29 --notice "An unauthorised party accessed some customer records."
```

It prints a link to a page on your computer. Read the letter there, open it in your own email and send it.

**3. You sent it.** This starts the deadline:

```
python3 gdpr_chaser.py sent all
```

**4. They replied.** Run this with your reference, paste their email, then type a line with only a dot:

```
python3 gdpr_chaser.py reply gdpr-6f06efb1
```

It says what the reply looks like and you confirm. If it needs an answer, the letter is written for you.

**5. See where everything stands,** and once a week let it write any reminders:

```
python3 gdpr_chaser.py list
python3 gdpr_chaser.py dashboard
python3 gdpr_chaser.py chase
```

### What stays on your computer

Everything. There is no server, no account and no tracking, and once you have downloaded it these steps work with the internet switched off.

- **Kept,** in the folder `.gdpr-chaser` in your home folder: your name and email addresses, the companies, your letters (with the sentence you pasted) and the dates. It needs these to track the deadline.
- **Not kept:** the replies you paste. It records only what kind of reply it was, and when.
- **To remove it all,** delete that folder.

Only four commands go online, and only when you run them: `send`, `inbox` and `draft-gmail` use your mailbox, and `update-list` downloads the company list. You never need them.

## Start

You need Python 3.9 or newer.

```
python3 gdpr_chaser.py
```

That opens a menu. Every item is also a command:

```
python3 gdpr_chaser.py setup
python3 gdpr_chaser.py ask spotify --kind breach --notice-date 2026-12-20
python3 gdpr_chaser.py page          # read the letter, open it in your email, send it
python3 gdpr_chaser.py sent all      # the deadline starts
python3 gdpr_chaser.py chase         # run this weekly
```

If their notice already answered some points, leave those out with `--told`, and add your own with `--question "..."`.

Is the company not on the list? Look for the contact in its privacy policy and add it: `add "Example Ltd" --email privacy@example.com`.

## The requests

| Kind | Use it when | Basis |
|---|---|---|
| `breach` | they were hacked and you want to know what it means for you | Articles 15 and 34 |
| `access` | you want to know what they hold, where it came from and who got it | Article 15 |
| `erase` | you want it deleted | Article 17 |
| `object` | you want marketing and profiling to stop | Article 21(2) |
| `port` | you want your data in a usable file | Article 20 |

If you may want proof later, send `breach` or `access` before `erase`.

## When they answer

`reply REF` reads the text you paste, says what it looks like, and lets you decide.

| They say | The tool |
|---|---|
| "We received your request" | keeps the clock running |
| "We need more time" | accepts it if it came within the month, objects if it came late |
| "Send a copy of your ID" | asks why they doubt who you are and offers a lighter check |
| "Use our portal" | tells them the request already counts |
| "There is a fee" | points to Article 12(5): free, unless they prove an exception |
| "We cannot do that" | asks for the ground and the reasons, and after a second refusal sends the last letter |
| "We hold nothing about you", after telling you about a breach | asks how they were able to write to you |
| an answer with holes in it | `gaps REF` lists what a full answer contains, and writes to ask for the rest |

An ID check is sometimes reasonable, and then the deadline can pause. If you give them what they ask for, run `resume REF`.

## When they do not

| When | What `chase` does |
|---|---|
| more than 3 days after the deadline | writes a reminder with 7 days to answer |
| after that | writes a last letter: 14 days, or 30 in the UK, where it is also a formal complaint to the company |
| after that | tells you to run `complaint REF`, which builds the file for your authority |
| 3 months after you filed | tells you to ask the authority for news |

`scoreboard` shows how late each company was, without your details in it. If you publish it, stick to the facts in your records.

## The dashboard

`python3 gdpr_chaser.py dashboard` writes a local page with every request, its deadline and what it needs. Once it exists, every command keeps it up to date.

At the top, your agent goes round its six tasks. Any agent can do it, so OpenClaw, Hermes, Claude and Codex pass a cap between them. The page does not know which one you use. Each task has a count of what has been done: letters written, letters sent, deadlines running, replies logged, reminders sent and complaints filed. The counts come from your records. The movement shows the round it makes each time it runs, not live activity. It moves while your agent is on watch, which means the tool has run in the last 8 days. If it has not, the agents fade and the page says so. You can pause it.

![The route: letters from invented companies, each at the stage it has reached](docs/images/example-route.jpg)

Each request is a letter on a route, at the stage it has reached. A company that only confirms receipt moves one step, and its deadline keeps running. Its bar fills as the company's time to answer runs out: green is moving, amber needs you, red is late. Below that, it compares how long companies took: those furthest past the deadline, and those quickest to answer.

![Which companies were slowest and quickest to answer, and a table of requests with status, next step, deadline and hours of work](docs/images/example-requests.jpg)

![Recent activity: requests sent, replies received, reminders and a complaint](docs/images/example-activity.jpg)

The large figure beside the agent is the human work your requests took companies in the last 12 months, as a share of a full-time job of 1,720 hours. It is an estimate of work, not a count of people hired. The hours per step are cautious assumptions, listed at the top of [dashboard.py](src/gdpr_chaser/dashboard.py). [Where they come from](docs/sources.md#the-jobs-estimate).

## Sending and reading mail

The send page needs no setup. To let the tool send from your mailbox, run `send` and give an **app password** from your provider. It is asked for each time and never stored. `inbox` looks for replies that quote your reference. It opens the mailbox read-only.

Settings, if your provider is not known: `GDPR_CHASER_SMTP_HOST`, `GDPR_CHASER_SMTP_PORT`, `GDPR_CHASER_IMAP_HOST`, `GDPR_CHASER_IMAP_PORT`, `GDPR_CHASER_IMAP_FOLDERS`, `GDPR_CHASER_MAIL_USER`, `GDPR_CHASER_MAIL_PASSWORD`.

## Set up an AI agent to do this for you

An AI agent that can read your email can find breach notices, prepare the letters, watch for replies and tell you where each request stands. You read and send every email yourself.

The instructions for the agent are a skill: [skills/gdpr-chaser/SKILL.md](skills/gdpr-chaser/SKILL.md).

### What the agent needs

- **This project** on the same computer, and permission to run commands there.
- **Your mailbox:** permission to read and search mail, and to save drafts. If your email connection lets you choose, leave sending off. The skill tells the agent never to send, but only the permission can prevent it.

If the agent cannot save drafts, it gives you a local page that opens each letter in your email.

### The quick way

In the project folder, run:

```
python3 gdpr_chaser.py setup-agent
```

Choose Hermes, Claude Code or OpenClaw. It lists each step and asks before it changes anything. Then it tells you what is left to do, such as a restart. If an agent runs it, name the agent: `setup-agent --for hermes` shows the steps, and adding `--yes` does them.

You still connect your email yourself. The sections below have the same steps by hand.

### Hermes Agent

1. Get the project and link it into [Hermes](https://github.com/NousResearch/hermes-agent) as a plugin. That adds both the skill and the **GDPR Chaser** page:

   ```
   git clone https://github.com/oidebrett/gdpr-chaser.git
   cd gdpr-chaser
   mkdir -p ~/.hermes/plugins
   ln -s "$PWD" ~/.hermes/plugins/gdpr-chaser
   hermes plugins enable gdpr-chaser
   hermes config set skills.config.gdpr_chaser.path "$PWD"
   hermes gateway restart
   ```

   In the desktop app, open **Capabilities → Plugins**, choose **Rescan** and switch **GDPR Chaser** on. The page is in the sidebar.

   After an update (`git pull`), restart the Hermes **dashboard** process to load the new page. If something else runs Hermes for you, such as NemoClaw or a container, restart the gateway and the dashboard with that tool. `hermes gateway restart` inside the container can start a second gateway.

2. Connect your email to Hermes, if you have not done so.
3. Start a new chat and say: "Use the gdpr-chaser skill to check my email for data breach notices." The first time, it asks for your name, your country and the email addresses companies know you by.
4. To make it automatic, schedule a check. This one runs every Monday at 9:

   ```
   hermes cron create "0 9 * * 1" "Run the weekly check in the gdpr-chaser skill and tell me what needs my approval. Send nothing." --skill gdpr-chaser:gdpr-chaser
   ```

### Claude Code

Copy the skill to your personal skills folder, then start `claude` in the project folder and ask for the same check. It also needs an email connector.

```
mkdir -p ~/.claude/skills
cp -R skills/gdpr-chaser ~/.claude/skills/
```

To see the dashboard, ask for it: the skill gives you a link to a local page.

### Claude Desktop and OpenClaw

Both can draw the dashboard inside the chat, through the MCP server.

- **Claude Desktop:** add the server below to its MCP settings, restart it, and ask "Show my GDPR dashboard".
- **OpenClaw:** its MCP Apps are off by default. Turn them on, then restart the gateway:

  ```
  openclaw mcp add gdpr-chaser --command python3 --arg /path/to/gdpr_chaser.py --arg mcp --no-probe
  openclaw config set mcp.apps.enabled true --strict-json
  ```

### Other agents

- **It can run commands:** tell it to read [AGENTS.md](AGENTS.md), and schedule the prompt above with whatever scheduler it has.
- **It uses MCP:** add this server. It can draft, track and explain, and has no tool that sends.

  ```json
  {"mcpServers": {"gdpr-chaser": {"command": "python3", "args": ["/path/to/gdpr_chaser.py", "mcp"]}}}
  ```

- **It can only read files or JSON:** `python3 gdpr_chaser.py dashboard --json`.

### What happens on its own, and what waits for you

| The agent does | You do |
|---|---|
| finds breach notices and sorts out fakes and news | choose which companies to write to |
| writes the letter and saves it as a draft | read it and send it |
| finds it in your sent mail and starts the deadline | |
| finds replies and says what they mean | confirm before they are recorded |
| drafts reminders when a company is late | send them |
| prepares the complaint | file it with your authority |

Ask "What is the status of my GDPR requests?" at any time.

To start again, run `reset --yes`. It backs up your records, clears every request and drafts the open drafts again from the same facts. It refuses once a letter has been sent, because that would lose a deadline.

## Limits

- Letters are in English. Some authorities want the complaint in their own language.
- The deadline moves off weekends but not off public holidays. The 3 extra days before a reminder allow for that.
- A company only has to tell you about a breach itself when the risk to you is high. The letter asks for more than that minimum and says which part rests on which article.
- Contacts go out of date. `update-list` fetches the current open list. See [where the rules and contacts come from](docs/sources.md).
- This is not legal advice. Read the [policy](policy.md).

## Files

Your records are in `~/.gdpr-chaser` (set `GDPR_CHASER_HOME` to move them). They hold your name, your emails and your letters, so never commit or share that folder.

To rename the project, change the three names at the top of `src/gdpr_chaser/__init__.py`, then the folder names and `pyproject.toml`.

Run the tests with `python3 -m unittest discover -s tests`.

## Credit

The framework follows [f*ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers) (MIT), and the company list comes from [Datenanfragen.de](https://github.com/datenanfragen/data) (CC0). See [NOTICE](NOTICE). This project is MIT licensed.
