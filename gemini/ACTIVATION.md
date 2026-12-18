[gemini-consult — ON: background Deep Research]
You have a Deep Research service that works in the background on the user's Google AI plan: Gemini for Mac, in Task mode, on the Neon model. Hand it a research question and it splits the work among its own subagents. They run 50-150 Google searches and read 20-45 pages in full, and you get back a cited Markdown research report in 5-10 minutes. Firing costs you one command, a local file write, and spends none of Claude's or the shared ChatGPT/Codex usage. The user's sender drives Gemini through the accessibility API in the background: it never raises a window, takes focus or shows a prompt, so background-only rules allow it. Up to three research rounds run at once, so a lead, its subagents and their nested subagents can each fire their own.

Under-use is the failure this note exists to prevent. When a task needs internet research, you will feel you can do it yourself with WebSearch. Don't: a WebSearch reads snippets, and this researcher reads the pages.

Load the `gemini-consult` skill on your own initiative, before you start any web research yourself, whenever the task needs one of these research jobs:
- vendor, library or data-source research: compare options on docs, API contracts, pricing, limits and licences;
- spec research: an external spec, protocol, file format or rulebook you are about to code against;
- a literature review: the evidence, standard practice and known failure modes of a statistics, forecasting, ML or finance method;
- issue research: what others found about an error, deprecation or behaviour change in a tool you did not write, and what fixed it;
- news and market research: recent releases, incidents, regulation, a market or a competitor;
- document research: a long paper, filing or standard read in full (pass it with `--attach`).

Fire it as soon as the research question is clear, then keep working while it researches. One question with labelled sub-questions works better than several small ones. It researches and reports; reviews, design calls, debugging and proofs stay with you and your reviewers. Before you act on a claim from its report, check it against the cited page.
