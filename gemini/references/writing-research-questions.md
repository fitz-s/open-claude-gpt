<!-- How to write --task for the Gemini lane. Sources: Google "Prompt design strategies" and "Gemini
thinking" (ai.google.dev/gemini-api/docs/prompting-strategies, /thinking), Gemini Apps Help on Tasks,
skills and Deep Research (support.google.com/gemini 17208717, 17094296, 18560919, 15719111), read
2026-12-15 through research rounds of this lane; the lane's own A/B rounds, 2026-12-15. -->

# Writing a research question for Gemini

The fixed template (`scripts/gc.py`, `QUESTION`) already carries the effort cue, the date anchor,
one parallel subagent per sub-question, full-page reading, cross-checking, the citation and
UNVERIFIED rules, the answer format and the final self-check. `--task` is only the delta. Never
repeat the template's rules in it: Google's guidance is that verbose, persuasive prompts make
Gemini 3/4 over-analyse.

## What a good `--task` contains

1. **The decision it feeds**, in one sentence: "Decision: whether our engine can move to venue Y
   with only a settlement-adapter change." Depth goes where the decision is.
2. **Labelled sub-questions (a), (b), (c).** Each label becomes its own subagent with its own
   searches. This is the lane's biggest lever: on one question, labelled sub-questions run as
   subagents took the round from 24 searches and 14 sources to 134 and 44. Give each sub-question
   one job; two to five of them.
3. **The time window and the sources that count**: "as of December 2026"; "the contract terms page
   and the rulebook first; Reddit only for disputes users report".
4. **The deliverable's shape**, if it is not prose: a table with named columns, a dated list, a
   yes/no with evidence. The template's five-part answer wraps around it.

## Context

- **`--context-file notes.md`**: text the template puts before the question (prior findings, the
  numbers you have, what is already ruled out). Gemini reads long context best there.
- **`--attach file.pdf`** (repeatable): a file Gemini must read in full: a filing, a paper, a spec,
  a CSV. It is copied into the exchange folder, which the Task sandbox reads without a connected
  folder, and listed in the request.
- **`--mention webcodex`**: the evidence is in a local workspace (code, logs, data). Name the project,
  the files or data window, and that the round is read-only; a check that writes goes to a temp
  directory.

## What to leave out

- Effort coaching, personas, "think step by step", "be exhaustive": the template sends Google's
  documented cue once, and personas do not raise factual accuracy.
- Brevity instructions: Gemini already defaults to short answers.
- Work Neon is weak at: code review, design judgment, proofs, root-cause analysis. Those go to
  chatgpt-consult. Gemini's job is to find, read and compare.
- Secrets, tokens, private code, customer data, personal details: everything here leaves the machine.

## Reading the answer

- Start with the load-bearing claims table: each row names the source, where in it the claim sits,
  and a short quote. Open the two or three rows your decision rests on and check the quote is there.
  On 2026-12-16 four of five quotes checked this way were verbatim and one was close; the earlier
  free-form answers gave numbers without saying which table or setting they came from.
- The run notes list subagents, searches and pages. A round under three minutes with few sources was
  too easy or too vague: sharpen the sub-questions.
- Verify any claim a decision rests on against the cited page. Community sources are dated
  anecdotes. UNVERIFIED items are open, not settled. Gemini sometimes states a UI or product detail
  for the wrong mode or product: check those against the thing itself.

## Example

```bash
python3 ~/.claude/skills/gemini-consult/scripts/gc.py fire \
  --title "Kalshi vs Polymarket weather markets: settlement rules" \
  --task "Decision: whether a temperature-forecast trading engine built for Polymarket's daily
high-temperature markets can be pointed at Kalshi's weather markets with only a settlement-adapter change.
(a) Kalshi: settlement source (NWS product, station per city), rounding and timing rule, strike
    structure. Quote the contract terms page.
(b) Polymarket: resolution source per city, rounding rule, resolution timing.
(c) Every material difference a settlement adapter would have to model, including fees, position
    limits and who can trade.
(d) Disputed or reversed resolutions on either venue in 2026, with links.
Deliver (c) as a table: dimension, Kalshi, Polymarket, adapter impact." \
  --request-key kalshi-polymarket-settlement-2026-12
```
