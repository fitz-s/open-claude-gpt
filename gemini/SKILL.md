---
name: gemini-consult
description: >-
  Background deep research on the user's Gemini plan (Gemini for Mac, Gemini 4 Neon, Task mode),
  returned as a sourced Markdown file, so search-heavy work does not spend Claude or the shared
  ChatGPT/Codex allowance. Use for: web and news research, what Reddit/X/Hacker News report, public
  docs, pricing and API contracts, vendor or tool comparisons, reading long PDFs or filings, any
  investigation that needs many searches and full-page reading; with `--mention webcodex`, questions
  whose evidence sits in the local workspace. Neon reasons less deeply than ChatGPT Pro: not for code
  review, design decisions, proofs or root causes. Answers are claims to verify, not verdicts.
allowed-tools: Bash(python3:*)
---

# gemini-consult

The research side lane of open-claude-gpt. It shares nothing with chatgpt-consult: its own queue
(`/private/tmp/gemini-exchange`), its own sender (a launchd agent), its own skill. Firing here never
touches a ChatGPT round.

| | chatgpt-consult | gemini-consult |
|---|---|---|
| Job | deep reasoning: review, design, proof, root cause | research: search, read, compare, report |
| Model | ChatGPT Pro (GPT-6 Astra Pro) | Gemini 4 Neon, Task mode |
| Depth | long thinking budget | shorter: small investigations and lookups |
| Round | ~25-90 min | ~5-15 min |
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

The last stdout line is one JSON envelope: `ok`, `rid`, `state`, and on success `answer_path`,
`model` (always `Neon`) and `working_s`. `code: failed` carries `detail` (Gemini's own reason when it
gave up): report it, do not re-fire in a loop. `still_running`: re-arm the same await.

Any agent, subagent or nested subagent may fire and await at the same time: each round is its own
Task chat in Gemini, and each caller holds only its own rid.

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
- Up to 3 rounds run at once (`GC_PARALLEL`), each in its own Task chat; more queue in fire order.
  The sender submits them one after another, a few seconds apart. Google caps an account at 15
  running tasks, the user's own included, and rounds draw on the plan's compute limit.
