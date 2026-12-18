---
name: gemini-consult
description: >-
  Background Deep Research: internet research, web research, literature review and market, vendor or
  API research, done by Gemini for Mac (Neon, Task mode) on the user's Google AI plan while you keep
  working. Use it instead of a WebSearch/WebFetch loop whenever a research task needs more than one
  quick lookup: 50-150 Google searches across parallel subagents, 20-45 pages read in full, a cited
  Markdown report in 5-10 minutes, no Claude or ChatGPT/Codex usage. Firing is a local file write; the
  user's sender drives Gemini in the background (no window raised, no focus taken), so background-only
  rules allow it. Fits: compare libraries, vendors, APIs or data sources (docs, pricing, limits,
  licences); research a spec or rulebook before coding against it; a literature review of a
  statistics, forecasting or ML method; known issues for a third-party error; recent releases,
  incidents or regulation; a long paper read in full (--attach). It researches; it does not review
  code, make design calls or debug.
allowed-tools: Bash(python3:*)
---

# gemini-consult: background Deep Research

Deep Research for coding agents: you hand over a research question, Gemini researches the internet in
the background and returns a cited report. The research side lane of open-claude-gpt. It shares nothing with chatgpt-consult: its own queue
(`/private/tmp/gemini-exchange`), its own sender (a launchd agent), its own skill. Firing here never
touches a ChatGPT round.

| | chatgpt-consult | gemini-consult |
|---|---|---|
| Job | deep reasoning: review, design, proof, root cause | Deep Research: internet research, literature review, cited report |
| Model | ChatGPT Pro (GPT-6 Astra Pro) | Gemini 4 Neon, Task mode |
| Depth | long thinking budget | shorter thinking, wide reading: 50-150 searches, 20-45 pages |
| Round | ~25-90 min | ~5-10 min, up to 3 at once |
| Spends | the shared ChatGPT/Codex weekly allowance | the Google AI plan |

## The whole path: two commands

```bash
# 1. Queue (a local file write). Always pass a stable --request-key: repeating it returns the same round.
python3 ~/.claude/skills/gemini-consult/scripts/gc.py fire --title "<sharp headline>" \
  --task "<the decision it feeds, then labelled sub-questions (a)(b)(c)>" --request-key <stable-key> \
  [--context-file notes.md] [--attach report.pdf] [--mention webcodex]

# 2. Await DETACHED (run_in_background: true): run fire's `next_command` verbatim.
python3 ~/.claude/skills/gemini-consult/scripts/gc.py await --rid <rid>
```

`code: disabled` (exit 3) means the user turned the lane off: do not fire again this session.
The last stdout line is one JSON envelope: `ok`, `rid`, `state`, and on success `answer_path`,
`model` (always `Neon`) and `working_s`. `code: failed` carries `detail` (Gemini's own reason when it
gave up): report it, do not re-fire in a loop. A round with no answer in 30 minutes fails as stuck;
re-fire it once with a new `--request-key`. `still_running`: re-arm the same await.

Any agent, subagent or nested subagent may fire and await at the same time: each round is its own
Task chat in Gemini, and each caller holds only its own rid.

## When to fire: the research jobs that pay

Fire at the moment the research question appears, not after you have searched yourself. A Deep
Research round costs one command; your own WebSearch costs context and reads only snippets.

| You are about to... | Research job: ask Gemini for |
|---|---|
| pick a library, vendor, model or data feed | a comparison table from primary docs: limits, pricing, license, maintenance, known issues |
| code against an API, protocol, file format or rulebook | the exact contract, its edge cases and recent changes, quoted from the spec |
| build on a statistical, forecasting or ML method | the literature: which methods win on which data, effect sizes, data needs, failure modes |
| choose parameters or thresholds from practice | what papers and practitioners use and why, with the ranges reported |
| debug an error in a tool you did not write | issue threads, changelogs and fixes others found, newest first |
| rely on a number (a limit, fee, deadline, rate) | the number with its source page and date, and any conflicting figures |
| ask what changed recently | release notes, incidents, regulation, announcements, dated |
| read a long paper, filing or standard | the full document via `--attach`, with your questions answered from it |

Research-grade rounds go deepest when the decision is named and the sub-questions split the field:
(a) the evidence for each option, (b) the conditions under which each wins, (c) the failure modes,
(d) maintained implementations. Several agents may each fire their own round at the same time.

## Write `--task`

The fixed template already carries maximum effort, the date, one subagent per sub-question,
full-page reading, cross-checking, per-claim links and dates, UNVERIFIED marks and the answer format.
`--task` carries only what it cannot know: the decision, labelled sub-questions, the time window, the
sources that count, the deliverable's shape. Read `references/writing-research-questions.md` before
the first fire of a session. Never put secrets, tokens, private code or personal data in `--task`,
`--context-file` or `--attach`: they leave this machine.

## Use the answer

Read `answer_path`. Check any claim a decision rests on against its cited page. Community sources are
dated anecdotes; UNVERIFIED items stay open. A round under three minutes with few sources was too
easy or too vague: sharpen the sub-questions and ask again.

## Facts (measured 2026-12-15)

- Every round is sent in Task mode on Neon, re-checked right before Submit; otherwise it fails
  unsent. Task mode has no thinking-level control, so the template's effort cue is the only lever.
- Gemini has Google Search, full-page reading, background subagents, a cloud sandbox and the
  exchange folder. Deep Research mode is not callable from Task mode.
- Gemini holds any sandbox command it flags as unsafe (for example a script that calls a web API)
  until the user presses Allow; unattended, the task stalls. The template therefore forbids
  network code and keeps the research on Gemini's own search and page-reading tools. Observed
  2026-12-16: one of eight rounds stalled this way and timed out.
- Up to 3 rounds run at once (`GC_PARALLEL`), each in its own Task chat; more queue in fire order.
  The sender submits them one after another, a few seconds apart. Google caps an account at 15
  running tasks, the user's own included, and rounds draw on the plan's compute limit.
