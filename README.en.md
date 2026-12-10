# firsthand-kb

[한국어](README.md) | English

> What you collect is someone else's knowledge. Only what you try becomes yours.

A template for a personal knowledge base that you run together with an AI agent. You drop material in, and the machine
files it and weaves it by topic. When you pick something from it, make something with it and see the result, that is
when it becomes your knowledge.

It is six markdown folders, one rules file and four skills. There is nothing to install and no database.
It was built and tested with Claude Code. With Codex, finding and the MCP connection were checked; with Hermes, reading
the skills and the MCP connection. Filing, making and feeding results back have only been run with Claude Code.

**This is an early version.** So far it has been tested with made-up users and synthetic material. No one has yet used
it for real over several weeks. What was and was not tried is listed in [docs/design.md](docs/design.md) (in Korean).

The kit itself is written in Korean: the rules, the skills, the templates, the docs and the messages `kb.py` prints.
Your own material can be in any language, and the agent talks to you in yours. See [Language](#language).

## Philosophy

**Collecting is now almost free.** An AI saves an article, summarizes a video or tidies your notes in seconds, so material
piles up far faster than before. But if the next post, talk or proposal you make is no different, a bigger pile is not
something you know. It is something you have.

**Knowing comes from doing.** What others said stays secondhand however neatly it is filed. It becomes firsthand only after
you use it in your own work, see the result and work out where your prediction was off. This template draws that line with
folders: what others said lives in `sources/` and `wiki/`, what you have tried lives in `notes/`. The name comes from this: firsthand-kb is a knowledge base (kb) of
what you know firsthand.

**The machine and the person do different jobs.** Moving, grouping, and finding claims that disagree and setting them side
by side is work a machine does well. Choosing what to believe, guessing the result in advance and asking why it turned
out that way is work the person has to do. A machine that does that thinking for you is convenient, and you learn nothing.
So here the machine asks you first and adds its own view afterwards.

## Vision

**Make making the way you learn.** Each post, video or proposal becomes a small experiment. Before you make it, you note
what you used and what you expect; when the result comes in, you revise what you know. You learn more accurately the more
you work, without setting aside time to study. That is what this template is for.

After a year of use, this is what we hope is there.

- **Dozens of claims you have tried and revised, not thousands of things others said.** Each says where you heard it,
  when you used it, what happened, and so how far it holds.
- **A record of predictions that missed.** Knowing what you guessed wrong makes the next guess better.
- **An archive that tidies itself.** Drop things in and sources and wiki pages build up, with the places where sources disagree in plain view.

**It outlasts the tools.** Everything is markdown files and git. If the agent you use today is replaced tomorrow, the
knowledge moves with you as it is. Other systems only read this folder, and the only way in is `inbox/`.

**Who it is for.** People who make things and watch how they land: solo creators, marketers, consultants and teachers who
make posts, videos, talks or proposals and get results back as numbers or reactions.

## How it works

Plenty of tools collect material. Few make sure the material gets used in what you make, or that the results change what you believe.
This template writes that loop into a few folders and fields, and a check command tells you where the loop is broken.

```
 inbox/  →  sources/  →  wiki/    ⇢  notes/   →  outputs/
 drop       digest       machine     I choose    make it, then
                         weaves                  record the result
                                       ↑                  │
                                       └─ results revise the note ─┘
```

- **What the machine does.** It turns what comes in into a digest, weaves digests on the same topic into a wiki page, and writes down where sources disagree. It runs without a person.
- **What the person does.** Pick "I'll take this as mine" from the wiki, write a one-line prediction before making something, and look at the result.
- **What counts as knowledge.** A note starts as `seed`. It becomes `tested` only when something made with that note has a result recorded.
  `tested` means you used the claim once and wrote down what happened, not that the claim proved right. How far it held
  is kept in the note's "써 본 기록" (record of use).

## Six folders

| Folder | Holds | Who writes it |
|---|---|---|
| `inbox/` | Anything not yet filed. Drop whatever you have | Me, automation, other systems |
| `sources/` | What others said and my own records. Digests and originals | The machine |
| `wiki/` | What the sources say, topic by topic | The machine. It can reweave a page at any time |
| `notes/` | Claims I have accepted and tried. One claim per file | Me (the agent takes dictation) |
| `outputs/<kind>/` | What I made and how it went | Me and the agent |
| `me/` | Me, my fields, what I am working on | Me |

A new field of work does not add a folder. A field is a value in the `domains` field and one section in `me/domains.md`.

## How to use it

There are four things to say every day. Just say them to the agent, in English or Korean.

| You say | What happens | Procedure |
|---|---|---|
| "file these" / "넣어 줘" | Empties `inbox/` into sources and weaves them into the wiki. Scheduled, it runs with no one there | `kb-in` |
| "find what I have on …" / "~ 찾아 줘" | Looks in tested notes, untested notes, the wiki, then sources, and says which layer each answer came from | "찾는 법" in `AGENTS.md` |
| "let's make …" / "~ 만들자" | Searches first, you pick what to use, you write a one-line prediction, then it makes it | `kb-make` |
| "the results are in" / "결과 나왔어" | Records the result, compares it with the prediction, revises the notes that were used | `kb-back` |

### What you need

- An AI agent that reads and writes files. It was tested mostly with Claude Code. With Codex, only finding and the MCP
  connection were tried.
- git. It runs without it, but with git you can undo what the machine changed, and overlapping wiki pages get merged.
- Python 3.9 or later, for `kb.py` (search, index, check). Without it the agent finds things with `grep`.

### 1. Once, at the start (10 minutes)

1. Create your own repo with GitHub's "Use this template", and make it **private**. If you `git clone`d instead, point
   the remote at your own private repo.

   ```bash
   git remote set-url origin <your private repo URL>
   ```

   There is a reason to make it private. The full text of everything you file is kept in `sources/…/raw/` and goes into
   git. Putting other people's writing in a public repo republishes it. Your notes and outputs, with your numbers, go
   into git too.
2. Open an agent in that folder. For Claude Code (for Codex, type `codex`):

   ```bash
   cd my-kb
   claude
   ```

3. Say "let's get started". The agent asks five things, one at a time: what you do and for whom, what you mostly make,
   your fields and, for each, a question you want answered now, what you are working on, and whether you handle other
   people's private material. The answers go into `me/`, and each kind of thing you make gets an `outputs/<kind>/` folder.
   `me/` is kept out of git by default (`.gitignore`), so it does not go up to the remote. `notes/`, `outputs/` and
   `sources/` (except the confidential folder) do go into git, which is why step 1 makes the repo private.
4. Read the example in `docs/example/` (in Korean), then delete it if you like.

Keep the fields and questions narrow. The machine weaves into the wiki only the claims that fall inside them.

When this kit gets a new version, section 6 of [docs/connect.md](docs/connect.md) (in Korean) shows how to pull it into
your repo.

### 2. Adding material — "file these"

Drop articles you read, video transcripts or notes, meeting notes and performance sheets into `inbox/`, then say "file these".

- **Save the text, not just the link.** A file with only a link is filed as an address and not woven into the wiki.
- **If someone else's private material is mixed in, put it in `inbox/confidential/`.** It is never woven into the wiki
  and never goes out. When it is unclear, the machine files it as confidential and tells you.

The agent moves the original into `sources/`, writes a digest, and adds the claims that fall inside your fields to wiki
pages, one line each with a link to the source. Where sources disagree, it writes both sides under "엇갈리는 곳". A topic
with only one source gets no page yet; it waits for a second. At the end it rewrites `index.md`, runs the check, commits,
and reports in three lines.

### 3. Finding — "find what I have on …"

Ask something like "find what I have on welcome email timing". It looks in tested notes, untested notes, the wiki, then
sources, and says which layer each part of the answer came from. Where sources disagree it says so first. If there is
nothing, it says there is nothing.

### 4. Making — "let's make …"

Say "let's write this week's newsletter issue" and it goes in this order.

1. It finds three or four related items and shows which layer each comes from.
2. You pick what to use this time. A claim you pick from the wiki becomes your note (`seed`) on the spot.
3. You predict the result first, in one line. For example: "sending the welcome email the next morning will cut 30-day
   cancellations from about 12% to under 9%." If you are stuck the agent suggests one, and a suggestion you take as is
   is marked `(제안받음)` (suggested).
4. It makes the thing. The output is saved under `outputs/<kind>/` with the notes it used (`uses`), the prediction
   (`hypothesis`) and what to look at when (`check`).

In a hurry, say "just do it quickly" (그냥 빨리). The agent suggests what to use and a prediction in one go, and a "yes" moves on.

### 5. Feeding results back — "the results are in"

Say something like "the results are in: 30-day cancellations were 7%".

1. It writes what you saw into the output's `result`.
2. It sets the result beside the prediction and asks you first: "why do you think it turned out this way?" After your
   answer it adds what connects to other notes, what disagrees, and what to revise.
3. Each note that was used gets a line in its "써 본 기록" (record of use) and becomes `tested`. Changes to a claim are
   suggested by the agent and chosen by you. A claim shown to be wrong gets a narrower scope or is set to `retired`.

### 6. Looking back — "let's look back"

About once a month, say "let's look back". It shows outputs waiting for a result, results not yet fed back into a note,
and notes never used, then asks three things: what connected unexpectedly, what disagreed that you let pass, and what you
took for granted that turned out wrong. You answer them.

### 7. Running it unattended

**Know this first.** The command below was run by hand in an environment set up to look like a scheduler's. It has not
been run under a real cron or launchd. Whether the agent can read your login when a scheduler starts it, and what
happens on a day the machine was asleep, is not yet known. If you schedule it, read the log for the first few days.

`kb-in` is written to run to the end without asking. Put this command in a scheduler such as cron or launchd and run it
once a day, and dropping files into `inbox/` is all you need to do.

```bash
claude -p "/kb-in" --model sonnet --permission-mode manual --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash(python3 kb.py:*)" "Bash(git status:*)" "Bash(git add:*)" "Bash(git commit:*)" "Bash(git rm wiki/*)"
```

The only shell commands allowed are `python3 kb.py` and four git commands. `--permission-mode manual` is what makes
commands outside this list get refused. An unattended run does not change notes and does not fetch the text behind a link.

This is the only one of the four to schedule. Finding needs someone there to hear the answer, and making and feeding
results back stop at the point where they ask you something. A scheduler does not know which folder to run in or where
`claude` is, so schedule it with `cd` and the full path, and send the report to a file. An example line and the settings
for use across several machines are in section 4 of [docs/connect.md](docs/connect.md) (in Korean).

**What it costs.** In testing, filing five or six short texts took one to two minutes and cost $0.30 to $0.50 at list
price on a mid-tier model (`--model sonnet`), as of December 2026. On a day `inbox/` is empty the agent still starts
once, which costs close to $0.20. On a subscription it uses up your usage limit instead of money. The command above
names the model it was tested with (`--model sonnet`). Without it, it runs on that machine's default model, and if the
default is a large model the cost roughly doubles.

**When it breaks.** Nothing tells you when the scheduled run breaks. If the log file (`$HOME/kb-in.log` in the
`docs/connect.md` example) has no new report, or files sit in `inbox/` for days, it has broken. That is also what happens
when a Claude Code option is renamed. If a run stopped partway, `python3 kb.py check` lists originals that were moved
but have no digest.

### Now and then

- `index.md`. Notes and wiki pages by field, outputs waiting for a result and recent sources, on one screen.
- `python3 kb.py check`. Broken links and the places where the loop is broken.
- A few wiki pages. Now and then, pick some and check each line against its source.

## Search and index

`kb.py` is a single file that uses only the Python standard library. It builds no index file and no database; it reads the files each time it is called.

```bash
python3 kb.py search "welcome email timing"
```

```bash
python3 kb.py index
```

```bash
python3 kb.py check
```

- `search` matches English from the start of a word, so "AI" does not hit "email". For Korean it treats a word with a
  particle attached, or spaced differently, as the same word. Different wordings for one thing are bridged by the
  `aliases` on wiki pages. When a wiki page matches, my notes linked to that page come up with it.
- `index` rewrites `index.md`, the first screen a person looks at: notes and wiki pages by field, outputs waiting for a result, recent sources.
- `check` reports broken links, duplicate names, a missing `summary`, notes marked `tested` without a result,
  results that have not been fed back into a note, notes that have never been used, and front-matter values that
  other tools cannot read because they lack quotes (such as `by: @creator_a`).

The repo works without `kb.py`. An agent can find things by running `grep` over the `summary` lines.

## Connecting other systems

An agent on the same machine only needs to be opened in this folder. It reads `AGENTS.md` and looks at the files directly.

To ask from another folder or another machine, `kb.py` becomes an MCP server. It is read-only and exposes only `notes/` and `wiki/`.
Confidential sources (`sources/confidential/`), originals (`raw/`) and `me/` do not go out under any setting. Text written in
notes and wiki pages is exposed as it is, so do not copy confidential content into a note. Run one of these once on the asking side.

```bash
claude mcp add kb -- python3 /absolute/path/kb.py mcp
```

```bash
codex mcp add kb -- python3 /absolute/path/kb.py mcp
```

```bash
hermes mcp add kb --command python3 --args /absolute/path/kb.py mcp
```

Programs that are not agents (automation tools, in-house systems) ask over HTTP.

```bash
python3 kb.py serve
```

This opens `GET /search?q=…`, `GET /get?id=…`, and `POST /mcp` for MCP. Details are in [docs/connect.md](docs/connect.md) (in Korean).

## Left out on purpose

- An approval queue. It piles up and never empties. Judgment happens at the moment of use.
- Hand-maintained indexes and logs. They drift. `index.md` is written by the tool, and history lives in git.
- Embeddings and a vector database. Not needed up to a few hundred or a few thousand pages. [docs/connect.md](docs/connect.md) describes how to attach one when it grows.
- Trust grades, routers, numbered layers. The folder is the permission and `status` is the grade.

## Language

The kit's own text is Korean. This is what that means in practice.

- **Tried with English material.** An unattended `kb-in` run was given three English articles and an English
  `me/domains.md`. It filed all three, wrote the digests and one wiki page in English, recorded the two points where the
  articles disagreed, and reported in English. `kb.py search` found the pages with English queries, and an English
  "find what I have on …" was answered from the wiki, with the disagreement first and the layer named.
- **Talking to it in English.** Four English requests each opened the right procedure, and the agent answered in
  English: "Let's get started." began the interview, "Let's write this week's newsletter issue about …" searched and
  asked what to use, "The results are in …: 7%" asked why before recording anything, and "File these." filed the inbox
  and committed. For `kb-make` and `kb-back` only the first turn was tried in English, not a whole round.
- **What stays Korean.** The section headings in generated files (they come from `_templates/`), the labels in
  `index.md`, the messages `kb.py` prints and the commit messages.
- **What must not be renamed.** `kb.py` reads two headings on wiki pages, `## 원천들이 말하는 것` (what the sources say)
  and `## 엇갈리는 곳` (where they disagree), and the prefix `링크만:` (link only) at the start of a link-only source's
  `summary`. Translate them and `check`, `index` and the search ranking stop seeing them.
- **Not tried in English.** Agents other than Claude Code.

## Limits

- If you never touch it, it is only a well-woven archive. `notes/` grows only when you choose claims and try them.
- `tested` marks that a result was recorded once. If one output used several notes, that single result marks all of
  them `tested`, and nothing records which note the result actually tested. Search ranks `tested` notes first, so when
  a claim misses, narrow its scope or set it to `retired`.
- Search hits only when the words match. Other wordings rely on the wiki's `aliases`, so for a topic the wiki does not have yet you search again in other words.
- An unattended run does not fetch the text behind a file that contains only a link. The link goes in as a source holding
  just the address and is not woven into the wiki. To have the text woven, save it and drop that in.
- Wiki quality depends on the model doing the weaving. Now and then, pick a few pages and check each line against its source.
- What was and was not tested is listed in [docs/design.md](docs/design.md) (in Korean), under "돌려 본 것과 안 돌려 본 것".

## License

MIT © 2026 @ai.sam_hottman. See [LICENSE](LICENSE).
