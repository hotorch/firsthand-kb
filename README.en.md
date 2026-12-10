# firsthand-kb

[한국어](README.md) | English

> What you collect is someone else's knowledge. Only what you try becomes yours.

A template for a personal knowledge base that you run together with an AI agent. You drop material in, and the machine
files it and weaves it by topic. When you pick something from it, make something with it and see the result, that is
when it becomes your knowledge.

It is six markdown folders, one rules file, four skills and `kb.py`, a single file that uses only the Python standard
library. There is nothing to install and no database. It was built and tested with Claude Code; with Codex and Hermes,
reading the rules and skills and the MCP connection were checked.

The kit itself is written in Korean. Your own material can be in any language, and the agent talks to you in yours.
See [Language](#language).

## Why

Collecting is now almost free. But if the next post, talk or proposal you make is no different, a bigger pile is not
something you know. It is something you have. What others said becomes yours only after you use it in your own work,
see the result and work out where your prediction was off. That is the difference between secondhand and firsthand
knowledge, and where the name comes from.

So this template draws that line with folders: what others said lives in `sources/` and `wiki/`, what you have tried
lives in `notes/`. It suits people who make posts, videos, talks or proposals and get results back as numbers or reactions.

## How it works

```
 inbox/  →  sources/  →  wiki/    ⇢  notes/   →  outputs/
 drop       digest       machine     I choose    make it, then
                         weaves                  record the result
                                       ↑                  │
                                       └─ results revise the note ─┘
```

- **What the machine does.** It turns what comes in into a digest, weaves digests on the same topic into a wiki page,
  and sets claims that disagree side by side. It runs without a person.
- **What the person does.** Pick the claims you will take as yours, write a one-line prediction before making
  something, and look at the result. The machine asks you for the prediction and the reading of the result first.
- **What counts as knowledge.** A note starts as `seed`. It becomes `tested` only when something made with that note has
  a result recorded. `tested` means you used the claim once and wrote down what happened, not that the claim proved right.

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

## Getting started

You need an AI agent that reads and writes files, git, and Python 3.9 or later. git lets you undo what the machine
changed. Python runs `kb.py`; without it the agent finds things with `grep`.

1. Create your own repo with GitHub's "Use this template", and make it **private**: the full text of what you file
   (`sources/…/raw/`), your notes and your outputs all go into git. If you `git clone`d instead, point the remote at
   your own private repo.

   ```bash
   git remote set-url origin <your private repo URL>
   ```

2. Open an agent in that folder (`claude` for Claude Code, `codex` for Codex) and say "let's get started". The agent asks
   what you do, what you make, your fields and the question you want answered in each, one at a time, and writes the
   answers to `me/`. `me/` is kept out of git (`.gitignore`). Keep the fields and questions narrow: the machine weaves
   into the wiki only the claims that fall inside them.
3. `docs/example/` (in Korean) shows one full turn of the loop. Read it, then delete it if you like.

To pull a new version of this kit into your repo, see the "git" section of [docs/connect.md](docs/connect.md) (in Korean).

## What you say

Just say these to the agent, in English or Korean. Four are for every day; "let's look back" is for about once a month.

| You say | What happens | Procedure |
|---|---|---|
| "file these" / "넣어 줘" | Empties `inbox/` into sources and weaves them into the wiki. Scheduled, it runs with no one there | `kb-in` |
| "find what I have on …" / "~ 찾아 줘" | Looks in tested notes, untested notes, the wiki, then sources, and says which layer each answer came from | "찾는 법" in `AGENTS.md` |
| "let's make …" / "~ 만들자" | Searches first, you pick what to use, you write a one-line prediction, then it makes it | `kb-make` |
| "the results are in" / "결과 나왔어" | Records the result, compares it with the prediction, revises the notes that were used | `kb-back` |
| "let's look back" / "돌아보자" | Shows outputs waiting for a result and notes never used, and asks what you learned | `kb-back` |

- **Filing.** Drop articles, transcripts, meeting notes and performance sheets into `inbox/`. Save the text, not just
  the link: a file with only a link is filed as an address and not woven into the wiki. If someone else's private
  material is mixed in, put it in `inbox/confidential/`. It is never woven into the wiki and never goes out.
- **Making.** You predict the result first, in one line. For example: "sending the welcome email the next morning will
  cut 30-day cancellations from about 12% to under 9%." In a hurry, say "just do it quickly" (그냥 빨리): the agent
  suggests what to use and a prediction in one go, and a suggestion you take as is is marked `(제안받음)` (suggested).
- **Feeding results back.** The agent first asks "why do you think it turned out this way?" Each note that was used
  gets a line in its "써 본 기록" (record of use) and becomes `tested`. A claim shown to be wrong gets a narrower scope
  or is set to `retired`.

## Running it unattended

`kb-in` is written to run to the end without asking. Put this command in a scheduler such as cron or launchd and run it
once a day, and dropping files into `inbox/` is all you need to do.

```bash
claude -p "/kb-in" --model sonnet --permission-mode manual --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash(python3 kb.py:*)" "Bash(git status:*)" "Bash(git add:*)" "Bash(git commit:*)" "Bash(git rm wiki/*)"
```

- The only shell commands allowed are `python3 kb.py` and four git commands. `--permission-mode manual` is what makes
  commands outside this list get refused. An unattended run does not change notes and does not fetch the text behind a link.
- A scheduler does not know which folder to run in or where `claude` is. Schedule it with `cd` and the full path, and
  send the report to a log file. An example cron line and the setup for several machines are in the "예약" (scheduling)
  section of [docs/connect.md](docs/connect.md) (in Korean).
- It was run by hand in an environment set up to look like a scheduler's, not yet under a real cron or launchd. If you
  schedule it, read the log for the first few days.
- Filing five or six short texts took one to two minutes and $0.30 to $0.50 at list price with `--model sonnet`
  (December 2026). On a day `inbox/` is empty it still costs close to $0.20.
- Nothing tells you when a scheduled run breaks. If the log has no new report, or files sit in `inbox/` for days, it
  has broken. If a run stopped partway, `python3 kb.py check` tells you, and the next run picks up where it stopped.

## kb.py

A single file that uses only the Python standard library. It builds no index file and no database; it reads the files
each time it is called.

```bash
python3 kb.py search "welcome email timing"   # matches English from the start of a word; aliases on wiki pages bridge other wordings
python3 kb.py index                           # rewrites index.md, the first screen
python3 kb.py check                           # reports broken links and the places where the loop is broken
```

The repo works without `kb.py`. An agent can find things by running `grep` over the `summary` lines.

## Connecting other agents

An agent opened in this folder reads `AGENTS.md` and looks at the files directly. To ask from another folder or another
machine, `kb.py` becomes a read-only MCP server. Only `notes/` and `wiki/` are exposed; confidential sources, originals
(`raw/`) and `me/` do not go out under any setting. Text you copy into notes and wiki pages is exposed as it is, so do
not copy confidential content there.

```bash
claude mcp add kb -- python3 /absolute/path/kb.py mcp
```

The commands for Codex and Hermes, and how to ask over HTTP, are in [docs/connect.md](docs/connect.md) (in Korean).

## Language

The kit's own text is Korean: the rules, skills, templates and docs, the section headings in generated files, the labels
in `index.md`, the messages `kb.py` prints and the commit messages. An unattended `kb-in` run given English articles and
an English `me/` wrote its digests and wiki page in English and reported in English.

Do not translate two headings on wiki pages, `## 원천들이 말하는 것` (what the sources say) and `## 엇갈리는 곳` (where
they disagree), or the prefix `링크만:` (link only) at the start of a link-only source's `summary`. `kb.py` reads them,
and `check`, `index` and the search ranking stop seeing them if they change.

## Limits

- If you never touch it, it is only a well-woven archive. `notes/` grows only when you choose claims and try them.
- If one output used several notes, that single result marks all of them `tested`. When a claim misses, narrow its
  scope or set it to `retired`.
- Search hits only when the words match. For a topic the wiki does not have yet, search again in other words.
- Wiki quality depends on the model doing the weaving. Now and then, pick a few pages and check each line against its source.

## License

MIT © 2026 @ai.sam_hottman. See [LICENSE](LICENSE).
