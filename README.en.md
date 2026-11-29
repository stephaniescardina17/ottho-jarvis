<p align="center">
  <img src="docs/images/en/hero.jpg" alt="J.A.R.V.I.S.: your personal assistant, on your own server. Telegram, web interface, local voice, second brain." width="100%">
</p>

<h1 align="center">ottho-jarvis</h1>

<p align="center">
  <strong>A Jarvis-style personal assistant, installed on your VPS next to your Hermes agents.</strong><br>
  An Ottho Academy plugin for Claude Code and Codex: you answer a few questions, it does the rest.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-111111?style=flat-square" alt="Claude Code plugin">
  <img src="https://img.shields.io/badge/Codex-plugin-111111?style=flat-square" alt="Codex plugin">
  <img src="https://img.shields.io/badge/Hermes%20Agent-profile-111111?style=flat-square" alt="Hermes Agent profile">
  <img src="https://img.shields.io/badge/voice-Kyutai%20Pocket%20TTS-111111?style=flat-square" alt="Kyutai Pocket TTS voice">
  <img src="https://img.shields.io/badge/assistant-French-111111?style=flat-square" alt="Assistant speaks French">
  <img src="https://img.shields.io/badge/license-MIT-111111?style=flat-square" alt="MIT license">
</p>

<p align="center"><a href="README.md">Français</a> · <strong>English</strong></p>

<p align="center">
  <a href="#day-to-day">Day to day</a> ·
  <a href="#the-interface">The interface</a> ·
  <a href="#personalization-and-learning">Personalization</a> ·
  <a href="#the-voice">The voice</a> ·
  <a href="#your-projects">Projects</a> ·
  <a href="#alongside-your-other-agents">Architecture</a> ·
  <a href="#installation">Installation</a> ·
  <a href="#security-and-privacy">Security</a>
</p>

---

Jarvis is not one more chatbot. It is **your** assistant: it knows your name, your city, your habits and what you have told it. It sends you a brief every morning, reminds you of things at the right time and keeps track of your tasks. And everything runs **on your own server**, as one more profile in your Hermes.

- **On Telegram**: its own bot, which answers only you (and the people you allow).
- **In the browser**, optionally: an animated interface with its particle sphere, your day, your VPS status and the chat, by keyboard or by voice.
- **With your voice and its own**: it listens and answers aloud, with speech synthesis running on your VPS.

> **Language.** The assistant, its interface and the installation questionnaire are in French. It can address you formally or informally (*vous* or *tu*), as Monsieur, Madame or by your first name. This English page describes the plugin; the examples below are translated.

## Day to day

<p align="center"><img src="docs/images/en/journee.jpg" alt="A day with Jarvis: morning brief at 7:30, reminders, today's tasks, evening review at 8 pm." width="100%"></p>

You talk to it normally, on Telegram or in the interface.

| You say | Jarvis does |
|---|---|
| "Remind me Thursday at 6 pm to call the garage." | It creates a one-off reminder, confirms the exact day and time, then messages you at the right moment. Without a precise time, it suggests 9 am and says so. |
| "Note for tomorrow: send the invoice." | The task goes on tomorrow's list. An unfinished task moves on to the next day. |
| "What does my brain say about…?" | With the second brain connected, it searches your notes first, answers from them and cites the page. |
| "What's new on…?" | It searches the web and cites the source and date. With your Perplexity key, optionally, it runs a real written, sourced search, quick or in depth. |
| "Put that in my brain." | With the inbox enabled, it drops the research as a Markdown page, sources included. Your computer fetches it into your brain's `raw/` folder, where it is ingested like any source. |
| "Give me a recap." | In the interface, it answers with a card: tasks done, tasks left, next reminder. |

**The morning brief** arrives at the time you choose (7:30 by default): weather for your city, today's reminders, tasks noted the day before, AI news. You drop the sections you don't need and add your own, simply by saying what to look for ("the CAC 40 at closing"). Ten lines at most, nothing made up: a section with no news says "nothing notable".

**The evening review** (8 pm by default, optional) sums up the day, announces tomorrow's reminders, then asks which tasks to note for the next day. Your answers become the next day's tasks.

**The second brain** (optional) connects a folder of notes on your VPS, read-only: your methods, a project's documentation, an Obsidian vault. Jarvis has access to nothing else than that folder. It never writes there: with the **inbox** (optional), it offers to send a research to your second brain, drops the page on the VPS only if you say yes, and `jarvis recuperer-depot` brings it back to your computer.

## The interface

<p align="center"><img src="docs/images/en/interface.jpg" alt="The Jarvis web interface: weather, animated sphere with the VPS status, reminders and tasks, chat area." width="100%"></p>

A web page at your own address (for example `jarvis.your-domain.com`), designed as a control room.

- **The sphere**: an animated particle cloud in the center, inside a graduated HUD-style ring. It changes state when Jarvis listens, thinks or speaks.
- **Your VPS status, live**, around the sphere and refreshed every 10 seconds: CPU, memory, disk and Hermes response time. Under each value, a small segmented gauge: blue, then orange with a warning triangle past a threshold (CPU or memory at 90 %, disk at 85 %, Hermes above 1.5 s), then red at the critical threshold (CPU at 97 %, memory and disk at 95 %, Hermes above 3 s).
- **The weather** for your city, hour by hour and over three days (Open-Meteo, no key).
- **The "Aujourd'hui" (Today) tab**: your reminders, today's tasks to tick off and the morning brief, section by section.
- **The "J.A.R.V.I.S." tab**: what it knows about you, the skills it has learned and its routines (see below).
- **Your panels, in your order**: on a computer, reorder them with the mouse (or the keyboard) in the "Aujourd'hui" and "J.A.R.V.I.S." tabs. The order is kept.
- **Hermes and Telegram status lights** at the top of the screen: you see at once if something stops responding. While loading, three steps show under the bar: profile, Hermes, Telegram.
- **The chat**, by keyboard or microphone. Summaries and comparisons show up as readable cards.
- **Opening music**, if you want: your own MP3, played at launch then faded under the voice. No music ships with the plugin, for copyright reasons.
- **Discreet interface sounds** (sphere power-up, panels appearing, loading), synthesized for the plugin. You can replace each one with your own sound.

The interface is served over **HTTPS** (free Let's Encrypt certificate through Traefik), protected by a **password** and **two-factor authentication** (a 6-digit code from an app such as Google Authenticator, 2FAS, Aegis or 1Password, plus 10 recovery codes).

## Personalization and learning

<p align="center"><img src="docs/images/en/perso.jpg" alt="The J.A.R.V.I.S. tab (memories to approve, skills) and the Settings panel (form of address, formal or informal, tone, color, voice, music)." width="100%"></p>

### At installation

A questionnaire, one question at a time, always with a suggested default:

- your **assistant's name** (Jarvis, Alfred, Friday…);
- **how it addresses you**: Monsieur, Madame or your first name, **formally** (*vous*) or **informally** (*tu*);
- the **length of its answers**: concise, balanced or detailed;
- your **city** for the weather and time zone;
- the time and sections of the **brief**, the **evening review**;
- the **second brain** to connect, or not;
- your **extra rules**, which add to its own;
- for the interface: the **color** (cyan, red, green, amber, violet), the **voice** (male or female), the opening **music** and **two-factor authentication**.

Before anything is installed, you see a summary and a preview of its personality, and you approve.

### Any time, in Settings

The form of address (Monsieur, Madame, first name), **formal or informal**, answer length, color, city, voice, reading answers aloud, spoken greeting, sounds, music and security can all be changed from the interface, without reinstalling anything.

**Formal or informal?** The change applies at once in the interface: every request reminds Jarvis of the current setting, including for its polite phrases. Say "merci Jarvis": it will answer « Je vous en prie, Madame. » or « Je t'en prie, Claire. », never using the same phrase twice in a row. On Telegram, it keeps the choice made at installation; the `personnaliser` skill changes it there too.

### It learns from your conversations

- **It asks you.** When it learns something useful about you (a preference, a habit, a lasting context), it offers to remember it. Proposals appear in the J.A.R.V.I.S. tab, under **« À valider »** (to approve): a list that moves from one to the next, with a progress bar. **Nothing is kept without your consent.** Hermes approves memories through a messaging command: the interface gives you the command to send on Telegram (`/memory approve`). It never remembers a password, a code, a card number or health data.
- **The way it answers evolves.** What it knows about you guides its answers: if you told it you prefer short answers without jargon, it sticks to that. Once it knows you well enough, it sometimes allows itself a touch of humor drawn from your habits.
- **It learns skills.** After a successful task, say "remember how we did it": it saves the method (a short name, the steps, the pitfalls to avoid), you approve, and next time it does it the same way. Its skills appear in the J.A.R.V.I.S. tab, with how many times each was used.
- **Same memory everywhere.** Telegram and the interface talk to the same agent, with the same long-term memory and the same tools. Only the conversation thread is specific to each channel.

### Its guardrails

It posts nothing, pays nothing, sends no message and deletes nothing without your consent. Your own rules add to these, never replace them. It has no terminal, no access to the server's files and no browser: it acts only through its tools (memory, skills, scheduled tasks, web, today's tasks, read-only second brain).

## The voice

<p align="center"><img src="docs/images/en/voix.jpg" alt="The voice pipeline: browser microphone, Hermes, formatting, Kyutai Pocket TTS, playback in chunks." width="100%"></p>

### It speaks to you: Kyutai Pocket TTS, on your VPS

Speech synthesis is **[Pocket TTS](https://github.com/kyutai-labs/pocket-tts)**, by Kyutai, a lightweight model that runs on the CPU, with no graphics card.

- **Local and free**: no account, no API key, no usage limit. The text read aloud never leaves your server.
- **Its own container** (`<profile>-voix`), on the internal network only. The official binary (v4.0.1) is checked against its SHA-256 fingerprint when the image is built; the French model is downloaded once, then the container runs offline.
- **Two voices, chosen in Settings**: a male voice ("Peter Yearsley", CC0 license) and a French female voice (CML-TTS dataset, CC-BY 4.0 license). The new voice introduces itself as soon as you pick it.
- **Memory**: about 300 MB at rest, peaking around 530 MB. A richer model (`french_24l`) exists, twice as slow and more demanding (peak around 1.1 GB); the installer only offers it if your VPS has room.
- **Well pronounced**: before synthesis, numbers and times are written out in words ("18 h 30" becomes "dix-huit heures trente").
- **No waiting**: long answers are read in chunks of a few sentences; the next one is prepared while the current one plays.
- **Spoken greeting** when you log in, if you want: the time, the weather and the number of tasks for the day.

If the container does not respond, the interface falls back to the browser's voice, which sounds less natural.

### You speak to it: conversation mode

One click on the microphone opens a conversation: you speak, it answers aloud, then the microphone opens again by itself for what comes next. The conversation ends on "merci Jarvis", after 8 seconds of silence, or on another click. The music fades out while it listens.

Speech recognition is the browser's own (Web Speech): it works in Chrome, Edge and Safari, not in Firefox. In Chrome, what you say is transcribed by Google's servers. There is no wake word ("Hey Jarvis"): that would need a microphone that is always on.

The bundled voices come from open datasets. The plugin never clones a real person's voice.

## Your projects

<p align="center"><img src="docs/images/en/projets.jpg" alt="The Projects tab: a social media project open with its status, key figures, an alert, two visuals waiting and the safe actions; two other projects folded." width="100%"></p>

If each of your projects has its own lead agent (a Hermes profile with its own Telegram bot, often with a team under it), Jarvis can become their **master agent**. For example: a "social" agent that keeps your brand's editorial calendar and prepares the Instagram, LinkedIn and TikTok posts.

- **The Projects tab** appears as soon as a project is connected. For each one: status (running, needs attention, unavailable), summary, key figures, alerts and items waiting, refreshed every minute. One project opens at a time, the others stay folded with their status; a badge on the tab counts the current alerts, in red when one is serious.
- **Safe actions only**: pause and resume, always with confirmation.
- **Nothing to code in the interface**: the project shares its state through a read-only MCP tool (the contract is described, in French, in [references/maitre-cadres.md](references/maitre-cadres.md)).

<p align="center"><img src="docs/images/en/maitre.jpg" alt="Jarvis as master agent: you give an instruction, it passes it to the right lead agent (Social, Watch, Shop), and the instructions log keeps the answers and reports." width="100%"></p>

- **You give the instruction, it passes it on**: "ask the social agent for three post ideas for Thursday's trade show". The lead agent's answer appears in the **instructions log**, in the Projects tab.
- **Lead agents send it their reports**, and the morning brief sums up your projects.
- **Anything irreversible stays with you**: publishing, spending, approving content. You keep talking to each lead agent on Telegram, as before.

Connect, adjust or remove a project: `/ottho-jarvis:projets`. Removing a project takes away exactly what connecting it had added to the lead agent, and the Projects tab disappears when no project is left.

## Alongside your other agents

Jarvis joins your Hermes installation **without breaking anything**: it is one more profile, next to your other agents.

```
Your computer                           Your VPS
─────────────                           ───────────────────────────────────────────────
Claude Code or Codex                    Existing Hermes container (detected)
  ottho-jarvis skills      SSH        ├─ your usual agents (untouched)
  .ottho-jarvis/          ───────►    └─ jarvis profile: personality, memory,
    jarvis    (launcher)                      routines, Telegram bot, API with its own key
    <profile>.config.json
                                        <profile>-services   today's tasks, second brain (read-only)
                                        <profile>-web        interface, behind Traefik (HTTPS)
                                        <profile>-voix       Kyutai Pocket TTS (internal network)
                                        /opt/ottho-jarvis   the kit, instances, backups
```

- **The model and provider** come from your main Hermes profile: Jarvis uses the model you have already set up, and the kit does not touch it.
- **Your other profiles** are never modified. The Jarvis profile has its own API key, which opens only that profile.
- **No port is opened**: the Jarvis containers are on Hermes's private network. Only the interface goes through Traefik, over HTTPS.
- **One file describes everything**: `jarvis.config.json`, with no secret in it. The personality, profile settings, containers and routines are all generated from it.

## Installation

### Requirements

- A VPS with **Hermes already installed** (through the `ottho-hermes-vps` course or Hostinger's Hermes image).
- **SSH access with `sudo`** from your computer.
- For the interface: **Traefik** on the VPS and **a host name** pointing to it. No need to buy a domain: at Hostinger, the VPS already has a name (`srvNNNNNNN.hstgr.cloud`), and `jarvis.srvNNNNNNN.hstgr.cloud` works with no setup.
- For the local voice: about 1 GB of free memory on the VPS. Otherwise, the interface uses the browser's voice.

### Add the plugin

**Claude Code**, in a session:

```
/plugin marketplace add stephaniescardina17/ottho-jarvis
/plugin install ottho-jarvis@ottho
```

**Codex**, in a terminal:

```bash
codex plugin marketplace add stephaniescardina17/ottho-jarvis
codex plugin add ottho-jarvis@ottho
```

### Start the installation

```
/ottho-jarvis:installer
```

The installation is a conversation, step by step:

1. **Detection**, read-only: your Hermes container, its network, Traefik.
2. **Questionnaire** (see [Personalization](#personalization-and-learning)).
3. **Preview** of its personality, then a written **plan**: you approve before anything is written.
4. **Installation**, with a backup made before every write.
5. **Your secrets, typed by you**: the Telegram bot token (created with @BotFather) and the interface password. The agent never sees them.
6. **Hermes restart**, only with your consent.
7. **Real check**: every control green, then a real message to your bot.

### Commands

| Command | What it does |
|---|---|
| `/ottho-jarvis:installer` | Install Jarvis, or resume an installation in progress. |
| `/ottho-jarvis:personnaliser` | Change its name, how it addresses you, formal or informal, tone, city, brief, evening review, guardrails, second brain, people allowed on Telegram. |
| `/ottho-jarvis:interface` | Add, move or remove the interface; change the password; manage two-factor authentication, voice, music and sounds. |
| `/ottho-jarvis:projets` | Connect a project (its lead agent) under Jarvis, adjust it or remove it from the interface. |
| `/ottho-jarvis:statut` | See the status without changing anything: containers, profile, routines, bot, interface, backups. |
| `/ottho-jarvis:depannage` | Find and fix a problem: silent bot, missing brief, interface error. |
| `/ottho-jarvis:desinstaller` | Stop Jarvis while keeping its data; delete its profile only if you ask. |

## Security and privacy

- **Your secrets stay yours**: you type the Telegram token and the password yourself; the other keys are generated on the server. No secret goes through the conversation or the configuration file.
- **Nothing without your consent**: a written plan before any installation, a backup before every write, a Hermes restart only if you approve it.
- **Closed bot**: only the Telegram IDs you gave can talk to it.
- **Protected interface**: HTTPS, password, two-factor authentication, limited attempts.
- **Consented memories**: every memory waits for your approval, and never contains sensitive data.
- **Read-only second brain**: Jarvis reads the folder you choose, and nothing else.
- **Local voice**: speech synthesis runs on your VPS. Only speech recognition depends on the browser (Google in Chrome).

## Repository contents

| Folder | Role |
|---|---|
| `skills/` | The guided steps: install, personalize, interface, status, troubleshooting, uninstall. |
| `references/` | Rules, questionnaire, configuration, architecture, troubleshooting. |
| `scripts/jarvis.sh` | The local launcher, which talks to the VPS over SSH. |
| `kit/` | Copied to the VPS in `/opt/ottho-jarvis`: commands, generator, services (tasks, interface, voice), web interface. |
| `tests/` | `python -m unittest discover -s tests` |
| `docs/images/` | The images of the README files (`en/` for this one). |

## License

Code under the [MIT](LICENSE) license: you may use, modify and share it, keeping the copyright notice. It comes with no warranty. Sounds and voices keep their own licenses, below.

## Sound and voice licenses

- Interface sounds: synthesized for the plugin, see [`kit/web/sons/LICENCES.md`](kit/web/sons/LICENCES.md).
- Voices: Pocket TTS (MIT), Kyutai model (CC-BY 4.0), male voice (CC0), CML-TTS female voice (CC-BY 4.0), see [`kit/services/voix-pocket/LICENCES.md`](kit/services/voix-pocket/LICENCES.md).

<p align="center"><sub>An <a href="https://ottho.co">Ottho Academy</a> plugin.</sub></p>
