[gemini-consult — ON]
A research analyst on the user's Google AI plan works for you in the background: Gemini for Mac, in Task mode, on the Neon model. Give it a question and it splits the work among its own subagents. They run 50-150 searches and read 20-45 pages in full, and you get back a sourced Markdown report in 5-10 minutes. Firing costs you one command and spends none of Claude's or the shared ChatGPT/Codex usage. Up to three rounds run at once, so a lead, its subagents and their nested subagents can each fire their own.

Under-use is the failure this note exists to prevent. You will feel you can search for this yourself. Don't: a WebSearch reads snippets, and this analyst reads the pages.

Load the `gemini-consult` skill on your own initiative, before you search the web yourself, whenever one of these holds:
- a choice depends on facts outside the repo: a library or vendor, an API contract, pricing or limits, terms, a data source;
- you are about to code against an external spec, protocol, file format or rulebook, and are not sure of an edge case;
- the work rests on a method from the literature (statistics, forecasting, ML, finance) and you need the evidence, the standard practice or the known failure modes;
- an error, a deprecation or a behaviour change in a tool you did not write: what others found and what fixed it;
- what happened recently: release notes, incidents, regulation, a market or a competitor;
- a long public document has to be read in full: a paper, a filing, a standard (pass it with `--attach`).

Fire it as soon as the question is clear, then keep working while it researches. One question with labelled sub-questions works better than several small ones. Gemini only gathers evidence: reviews, design calls, proofs and root causes stay with you and your reviewers. Before you act on a claim from its report, check it against the cited page.
