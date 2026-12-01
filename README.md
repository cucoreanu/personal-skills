# personal-skills

Personal [Agent Skills](https://agentskills.io/) for Cursor / Claude Code / Codex.

```bash
npx skills add cucoreanu/personal-skills
```

## Skills

### remind-me

Creates and reschedules macOS Reminders (fast nudges) and private Calendar events (time blocks). Attaches user-provided files to Calendar events the same way Calendar.app does. Default schedule: next free day starting tomorrow unless the user names an exact time. Never shares calendars or invites to anyone. Use when the user says "remind me", "add a reminder", "move reminder", "reschedule reminder", "push that reminder to", "put this on my calendar", "schedule this", "block time", "don't let me forget", or asks to attach an image/file to a reminder event.

```bash
npx skills add cucoreanu/personal-skills --skill remind-me
```

- Path: [`skills/remind-me/`](./skills/remind-me/)
- Compatibility: macOS with Reminders and Calendar; AppleScript via `osascript`
- Scripts: `where.mjs`, `next-free.mjs`, `move-reminder.mjs`, `attach.mjs` (EventKit attachments)

### writing

Proofreads Slack-style workplace messages and teaches reusable writing patterns. Use when the user pastes a work message, Slack draft, status update, or asks for proofreading, tone, clarity, grammar, flow, or constructive feedback on writing they will send at work.

```bash
npx skills add cucoreanu/personal-skills --skill writing
```

- Path: [`skills/writing/`](./skills/writing/)
- Response shape: clean version → what changed and why → risk check → better pattern to learn

### penpot-design

Designs UI in Penpot via MCP with component discipline, flex alignment, outside-in build order, mockup/design modes, and optional skill updates from user feedback. Use for Penpot mockups, high-fidelity designs, Penpot MCP work, or component/variant refactors in Penpot.

```bash
npx skills add cucoreanu/personal-skills --skill penpot-design
```

- Path: [`skills/penpot-design/`](./skills/penpot-design/)
- Modes: `mockup` (low-fi validation; multi-alt only when asked) · `design` (higher fidelity)
- Canvas: outside-in (container → child shells → nested elements)
- Extendable: asks before capturing reusable user feedback into the skill; updates `personal-skills` after the current task, then reinstalls
- References: Material-inspired control alignment, Penpot API pitfalls, canvas build order
- Research notes: [`research/penpot-design-practices.md`](./research/penpot-design-practices.md), [`research/material-design-alignment.md`](./research/material-design-alignment.md)

### penpot-mockup

Plans and builds UI mockups in Penpot with user-centered workflow, fidelity levels, a six-step process, and outside-in canvas assembly. Use when creating mockups, screen mockups, wireframe-to-mockup work, low/high-fidelity UI, platform-specific layouts, or mockup design best practices in Penpot.

```bash
npx skills add cucoreanu/personal-skills --skill penpot-mockup
```

- Path: [`skills/penpot-mockup/`](./skills/penpot-mockup/)
- Execute builds with **`penpot-design`** (components, flex, API, outside-in tree)
- Fidelity: `low` (structure/flow) or `high` (color, type, polish)

### adapt-iphone-duo

Interviews the user one decision at a time about adapting an existing iPhone app to iPhone Duo and writes an adaptation decision record only after they confirm a shared understanding. Use when the user is designing or adapting an app for iPhone Duo, a folding iPhone, outer and inner displays, or side-placed controls.

```bash
npx skills add cucoreanu/personal-skills --skill adapt-iphone-duo
```

- Path: [`skills/adapt-iphone-duo/`](./skills/adapt-iphone-duo/)
- Output: `iphone-duo.md` in the app project, after the user confirms
- References: session rules in [`references/principles.md`](./skills/adapt-iphone-duo/references/principles.md)

### codex-babysitting

Monitors one GitHub PR for new review feedback, implements only meaningful fixes, and answers reviewers with evidence, friendly wit, and pushback on unrealistic or overly defensive comments. Use when the user asks to babysit, watch, or monitor Codex/reviewer comments on a PR.

```bash
npx skills add cucoreanu/personal-skills --skill codex-babysitting
```

- Path: [`skills/codex-babysitting/`](./skills/codex-babysitting/)
- Judgment model: `Fix` / `Expected` / `Unrealistic` / `Over-defensive` / `Needs direction`
- Guard rail: requires impact + plausible trigger + positive complexity trade-off before changing code
- Reply style: warm and lightly playful, with a visible footer naming the runtime model (or `Cursor Agent` when unavailable)

### fresh-branch

Runs scripts/fresh-branch.sh to detect the default branch, fast-forward it, and create a branch with the name the agent chooses. The agent checks the repo matches that result and, when the script fails or the check does not, tells the user what must change in the workflow. Use when the user asks to start a branch, branch off main or master, update the default branch and branch from it, or begin work from a fresh up-to-date base.

```bash
npx skills add cucoreanu/personal-skills --skill fresh-branch
```

- Path: [`skills/fresh-branch/`](./skills/fresh-branch/)
- Script: `scripts/fresh-branch.sh` — detect the default branch, fast-forward it, create the named branch
- Agent: chooses the branch name, checks the result, and reports what must change when the script does not succeed

### reading-browser-pages

Read and explore web pages through the user's running Ardia browser with the `ardia` CLI, reusing their logged-in session. Use when a URL is behind SSO or a login wall, when WebFetch returns only a page title or empty shell because the site is client-rendered, or when the user mentions Magnetic, Confluence, Jira, or another internal Cisco site. Also use when the user asks the agent to look at, read, open, or explore a page in their browser.

```bash
npx skills add cucoreanu/personal-skills --skill reading-browser-pages
```

- Path: [`skills/reading-browser-pages/`](./skills/reading-browser-pages/)
- Compatibility: Ardia running with "Let the ardia command control Ardia" enabled
- Commands: `ardia browse read` (background tabs, closed after), `ardia tabs`, `ardia browse here --read`, `links`, `screenshot`

### sync-money-manager

Reconcile MAIB card statements with the Realbyte Money Manager app on the user's phone and add missing entries only after approval. Use when the user wants to sync, compare, or import extrase de cont, MAIB PDFs, or card statements into Money Manager or the phone expense app.

```bash
npx skills add cucoreanu/personal-skills --skill sync-money-manager
```

- Path: [`skills/sync-money-manager/`](./skills/sync-money-manager/)
- Inputs each run: statement PDFs, the app URL, and the password. The URL and password are not stored.
- Script: `scripts/parse_maib.py` reconciles each statement against its own totals before any diff
- Writes to the app only after the user approves the proposed rows

### install-local-skill

Agent-only. After the user asks to create a PR for a new or updated skill under skills/ (never this skill), check project install vs source with scripts/diff-install.mjs; if missing or stale, ask to install locally via relative symlinks. Use when authoring or changing skills in this repo, opening a skill PR, or finishing skill work.

```bash
npx skills add cucoreanu/personal-skills --skill install-local-skill
```

- Path: [`skills/install-local-skill/`](./skills/install-local-skill/)
- `user-invocable: false` — agents invoke this; it is not a user slash command
- Scripts: `diff-install.mjs` (fast symlink/realpath check, `diff -rq` only if needed), `install.mjs` (relative `.agents` / `.claude` symlinks)

## License

MIT
