# Changelog

All notable changes to this project are documented here. Format loosely follows
[Keep a Changelog](https://keepachangelog.com/); this project uses date-based
releases until it stabilizes.

## [Unreleased]

### Changed — a consult now spends the shared ChatGPT/Codex allowance

- Since OpenAI's 2026-12-14 change, ChatGPT and Codex draw on one weekly usage allowance on Plus,
  Pro and Business; only Instant text chats are exempt. A Pro consult runs on a reasoning model, so
  every round now counts against the same pool as your Codex work. `CGC_WEEKLY_BUDGET` and the
  SessionStart line still count consult messages only, not that shared pool.
- **To keep the ChatGPT lane free of that pool, only Instant qualifies** (`CGC_MODEL=Instant`, or
  `--model Instant` per round), at Instant's much shallower depth. For search-heavy research the
  Gemini lane below spends the Google AI plan instead.

### Added — Gemini research side lane on macOS (opt-in, independent of the ChatGPT lane)

- **`gemini/`: a second lane for search-heavy research** on the Google AI plan. It drives Gemini for
  Mac (Gemini 4 Neon, Task mode) in the background through the accessibility API and returns a
  sourced Markdown report in 5-15 minutes. Separate skill (`gemini-consult`), queue
  (`/private/tmp/gemini-exchange`) and launchd sender (`com.open-claude-gpt.gemini`); installing,
  running or removing it never touches `chatgpt-consult` or its daemon. `gemini/install.sh` /
  `gemini/uninstall.sh`.
- **A stand-in, not an equal.** Neon's thinking budget is well below ChatGPT Pro's, so the lane fits
  small investigations and lookups. Reviews, design decisions, proofs and root causes stay on the
  ChatGPT lane.
- **Fixed research prompt.** Every round carries the same rules block, so the caller writes only the
  question. The block follows Google's Gemini 3/4 prompting guidance: critical rules first, caller
  context next, the question last; a current-date anchor; the documented "Think very hard" cue and an
  explicit maximum-effort instruction, because Task mode has no thinking control; one parallel
  subagent per sub-question; primary sources read in full; per-claim links and dates; UNVERIFIED
  marks; a final self-check. Measured on one question, the subagent rule took a round from 24
  searches and 14 sources to 134 and 44.
  `gemini/references/writing-research-questions.md` covers how to write `--task`.
- **`--attach FILE`** copies a file (a PDF, a filing, a CSV) into the exchange folder, which the Task
  sandbox reads without a connected folder, and names it in the request. The file's hash is part of
  the request key.
- **Send guard.** A round is sent only in Task mode on Neon. The sender re-checks both right before
  Submit, and otherwise fails the round without sending it.
- **Its own switch and config.** `gc.py off` / `gc.py on` turn the lane off and on without
  uninstalling: while off, `fire` refuses with `code: disabled` and the sender holds queued rounds.
  The setting lives in the lane's own config file (`~/.config/gemini-consult/config`, with
  `GC_PARALLEL`), separate from the ChatGPT lane's `~/.config/cgc/config`.
- **Proactive use.** `gemini/ACTIVATION.md` is a SessionStart note that tells every session the lane
  is there and when to fire it: before searching the web yourself, whenever a choice depends on
  facts outside the repo, a spec or rulebook must be coded against, or work rests on a method from
  the literature. `gc.py hook` (or `install.sh --hook`) installs it; `gc.py hook --remove` and
  `uninstall.sh` take it out. While the lane is off, the note says so instead. The skill now lists
  concrete research moments (library and data-feed choices, specs, literature and method evidence,
  parameter ranges, third-party errors, dated numbers, long documents).
- **Answers built to be checked.** The answer opens with a short actionable summary and a table of
  the 5-10 load-bearing claims, each with its source link, where in the source it appears, and a
  short quote; every number carries the setting it was measured in.
- **Described as Deep Research.** The skill description, the SessionStart note and the README now name
  the lane by the research jobs agents already know: background Deep Research, internet research,
  literature reviews, vendor, spec, issue and news research. They no longer read like the ChatGPT
  lane's review and design consults, which agents did not map to research tasks.
- **No unattended approvals.** Gemini holds a sandbox command it flags as unsafe until someone presses
  Allow; on 2026-12-16 that stalled one round (a script calling a web API) until it timed out. The
  template now keeps research on Gemini's own search and page tools, forbids network code, and has
  every subagent repeat the rule. A round with no answer in 30 minutes (was 60) fails as stuck.
- **Parallel rounds.** Each round is its own Task chat, which keeps running when the next round opens
  a new chat, the way consults once ran in separate browser tabs. The sender submits rounds one after
  another and never waits for an answer, so up to `GC_PARALLEL` (3) run at once; the rest queue in
  fire order. Any number of agents and nested subagents may fire and await at the same time, and two
  of them firing one request key at the same moment queue a single round. Gemini reports a round it
  cannot answer by writing `<rid>.failed`, which `await` returns as the failure reason.
- **Local evidence through WebCodex.** `--mention webcodex` names the user's WebCodex connector in the
  kick, which is how Gemini attaches a local MCP server to a turn. `webcodex_stdio.py` bridges
  Gemini's stdio MCP to WebCodex's HTTP endpoint and copies `structuredContent` into `content`,
  because Gemini reads only `content`.

### Fixed — two waits that burned the whole 90-minute budget on a round that could never answer

- **A safety-filter block is a terminal answer, not a slow one.** ChatGPT can replace a reply with
  "This content can't be shown / was flagged for possible …" (258 chars, no wrapper). The waiter read
  that as a short unwrapped stub and waited out the budget (2026-10-14), and the follow-up sent into the
  same thread then got no reply at all. The refusal is a NOTICE, not an answer, and is matched
  POSITIVELY from the live DOM (captured 2026-10-20): a leaf `<p>` whose whole trimmed text equals a
  contract heading (`refusal_headings`: "This content can't be shown", either apostrophe); its NEXT
  element sibling is a `<p>` starting with a contract reason (`refusal_reasons`: "This content was
  flagged for possible"); their shared parent holds an `<a>` whose href is `https://chatgpt.com/...`
  (`refusal_link_hosts`; the captured link is /cyber, any path accepted); and none of it sits in the
  answer's prose (`prose_container`) or an attachment card (`attachment_card`, `[data-file-reference]`:
  a file named like the heading is a card, not the notice). It must be inside the round's own interval
  (one `_INTERVAL_END_JS`, shared with the answer read) and is never read while the stop button is up.
  The reason text is part of the evidence (`refused_note`): the wait ends when the same heading AND
  reason are read on two consecutive polls, compared in full, with `CGC_ERROR remote_refused`. The round
  is `failed` with code `remote_failed` and the human_action "ChatGPT's safety filter blocked this
  round: rephrase the security framing (e.g. describe it as code review) and re-fire with a new
  --request-key". No automatic continue is sent into a refused thread; a wrapped answer outranks a
  refusal, and a refusal outranks a continuable `turn_failed`.
  The link is part of the match on purpose: it is on the captured page, and a UI that drops it fails
  closed (the wait falls back to its own budget) rather than guessing. A real answer that merely opens
  with the phrase, or is still streaming it, renders inside the markdown container and is never a refusal.
- **A sent round with no generation and no reply is dead, not slow.** 2026-10-18: the tab read
  `gen=False node=none ac=0` for 5400 s because the thread was parked on a pending tool-approval prompt
  (the server transcript holds one user message and ends on an unanswered `confirm_action`). After
  `CGC_NO_GENERATION_S` (default 900) of continuous deadness the wait spends its one stale-tab reload,
  rechecks for 120 s, then ends `no_generation`: `possibly_accepted`, retrieve, never re-send, with the
  likely cause named. A thinking round keeps the stop button or a reply node up and is never cut; any
  sign of life restarts the clock -- an approval card seen or answered, and a failed read, included.

### Fixed — install, uninstall, doctor and config lifecycle (v0.6 review)

- **Upgrade stops the daemon before replacing files.** `install.sh` used to copy the new tree over a
  running daemon and restart it afterwards, so the daemon imported modules lazily from a half-replaced
  tree. It now stops the launchd job, waits until the daemon process has exited and `daemon.lock` is
  free, swaps in a staged copy, starts the daemon and checks its heartbeat names this install's store
  schema. "Gone" is judged by the process and its lock, never by heartbeat age (a draining daemon has a
  stale heartbeat and still runs the files). A daemon that will not stop, or one running outside launchd
  (`cgc watch`), stops the install before anything changes. The swap is a transaction: any failure after
  the old tree was moved aside (a rename, the new daemon not coming up, Ctrl-C) puts it back and restarts
  the old daemon, and an existing `.bak` is parked, never deleted before the new daemon is verified.
  Older code is refused over a newer store before anything is stopped. New verbs: `cgc daemon-stop`,
  `daemon-start [--any]`, `daemon-pid`; `cgc uninstall-daemon` and `install-daemon` now wait for the
  process to exit (`uninstall-daemon` keeps the plist if it will not).
- **Two Linux-only failures fixed.** `uninstall.sh --purge` identified a planned file by device and inode
  alone; Linux hands a freed inode number to the next file created, so a file someone put in place of the
  planned one could be deleted. The plan now carries a fingerprint (device, inode, size, nanosecond mtime,
  SHA-256 of the whole file, read through one descriptor with `fstat` before and after) and the delete
  step requires all of it. A file that changed while being read is not planned. This is verification, not
  an atomic delete: a same-user swap between the final check and the unlink stays a documented residual.
  A pid that is not a positive integer never reaches `kill` (`kill(0)` and `kill(-n)` mean process
  groups), in the doctor, in `bin/cgc` and in the installer's stage cleanup. The daemon-process probe read the
  command line from `ps -o command=`, which procps truncates to `$COLUMNS`, so on CI a long interpreter
  path hid the script name and a live daemon was reported as not running; it now reads `/proc` where
  there is one, calls `ps -ww` otherwise, and treats a process it cannot inspect as running.
- **A rename that lands in the wrong place is detected, and the recovery rename is signal-safe.** Every
  `mv` of the swap is `mv -n` after a free-target check and is then verified by file identity: the target
  path itself (not what a symlink planted there points at) must be the moved tree. If a tree went into a
  directory that appeared at the target, the install fails loudly with both paths and the stray location,
  rolls back from where the tree really is, and reports where the old tree ended up if even that fails;
  it never continues or reports success. The SIGKILL-recovery rename (`.bak` back to the install path) and
  the record that the daemon is owed a start are one deferred step, so a TERM between them can no longer
  leave the daemon unloaded. `uninstall.sh --purge` also re-tests, at delete time, that a planned path has
  not become the config file. Another same-user process writing into the skills directory during an
  install is out of scope beyond this detection.
- **A signal can no longer strand an upgrade half way.** The renames of the swap run with signals
  deferred and a signal that arrives meanwhile is acted on right after them. The rollback reads the disk
  by file identity (device and inode) instead of trusting its progress variables, removes whatever occupies
  the install path (the new tree, or the `--link` symlink, as a link) before moving the old tree back, and
  never renames onto an existing path, so it cannot nest a tree inside another or write into the repo a
  `--link` install points at. Re-running `install.sh` after a SIGKILL that left the old tree only at
  `.bak` now restores it first instead of reporting success over an empty install path.
- **`uninstall.sh --purge` protects the config by identity and deletes the plan it showed.** Paths are
  compared by device and inode, not by spelling: a case alias (`ACTIVE.JSON` for `active.json` on APFS), a
  hard link or a symlink to the config file is the config file, and so is every "inside the tree being
  deleted" test. The delete step is handed the printed plan and re-checks only those paths (regular file,
  same inode, tool-shaped name); it never scans again, so a file created or swapped after the plan was
  shown is left alone.
- **`uninstall.sh` removes things in a safe order, keeps the journal, and deletes only what the tool
  wrote.** Every path is resolved and checked before anything changes. The service is stopped (process and
  lock, not heartbeat) and removed first, then our `SessionStart` entry leaves `settings.json` (JSON-aware;
  other hooks untouched; `.bak` kept), then the code goes. `settings.json` fails closed: unreadable or
  unsafe stops the uninstall, and only readable invalid JSON can be skipped, with `--force`. The consult
  store (`control.db`, `-wal`, `-shm`, `control.db.v<n>.bak`) is kept unless `--purge`, which lists every
  path and deletes regular files of the tool's own names one by one (database and backups must carry a
  SQLite header), never a directory recursively and never because its name contains `cgc`. A store or
  config file inside the tree being deleted is refused up front; the config file is never deleted. The
  old purge ran `rm -rf` on `CGC_STORE_DB`'s directory and on a scratch dir picked by name, which could
  take a user directory or the config with it, and its message pointed at `/tmp/cgc` although the store
  lives in `~/.local/state/cgc`.
- **`cgc doctor` reports three verdicts and is ready only when it can send.** `installed`, `can_send`
  (daemon heartbeat live and serving this install's store and schema, debug Chrome port answering) and
  `can_read` (store readable at a known schema). No daemon is not ready (exit 3); it used to be a
  warning, so a machine that could not send printed "all checks passed". The required-file list now
  matches what the code loads (`chatgpt_contract.json`, `fixture_dom.js`, `cgc_drift.py` and every
  other module; `retrieval_window.js` is gone), and a test pins the list to `skill/scripts`.
  `--json` gains `ready` and `verdicts`. The debug-port probe no longer goes through `http_proxy`.
- **`cgc_config` validates and writes safely.** A key must be `CGC_` plus capitals, digits or `_`; a
  key no script reads is stored with a warning (a typo); a value with any character `str.splitlines()`
  treats as a line break (`\v \f \x1c-\x1e \x85 U+2028 U+2029` as well as `\n \r`) or NUL is refused,
  because the reader would see a second line; `CGC_PORT`, `CGC_WEEKLY_BUDGET` and the on/off flags must
  parse, and a hand-edited bad value is skipped at load with a message instead of crashing every
  command. Writes take an exclusive lock, re-read the file under it and replace it through a unique
  temp file, so concurrent `set`s all land; the old fixed `<config>.tmp` lost updates and made two of
  three concurrent writers crash. Only a missing file is an empty config: an unreadable or non-UTF-8 file
  aborts the write and is left as it was (it used to be replaced by one line). `cgc doctor --deep` opens
  its CDP websocket on a socket of its own, so `HTTP_PROXY` can no longer tunnel the loopback connection.
### Fixed — a sentence in a prompt no longer waives the public-source rule

- `fire --workspace NAME` now records the workspace in the round (`consult_meta.workspace`). The
  gate exempts a link-less prompt only for a stored round that records one, found by the rid on the
  prompt's first line and the sha256 of the exact bytes, and only when `CGC_WORKSPACES` lists the
  workspace and `CGC_APPS` lists a mention. Before, the line `Source: local workspace ...` anywhere
  in the text was enough. A prompt that only contains it, a bare `enqueue`, or a workspace you did not
  register is refused; **set `CGC_WORKSPACES` before using `--workspace`**. The enqueue pre-check and
  the daemon's gate use one predicate, and the gate opens the store read-only.
- **The gate now judges the URL a browser will request.** One parse of every GitHub link feeds the
  visibility, existence and gist checks. Refused (not normalized and accepted): a `.`/`..` segment
  (`github.com/ok/ok/tree/main/../../../../other/private` reached a repo the gate never vetted),
  percent-escapes (`%66itz-s/...` skipped every existence probe), userinfo, ports, `http://`, a
  trailing-dot / non-ASCII / escaped host, backslashes, empty segments, and a segment ending in `.`
  (`main..` was silently checked as `main`).
- Reference checks cover every PR and tree / blob / commit / compare / raw link, in prompt order (they
  stopped after eight, in set order). A ref with `/` is one ref (`feat/x` was cut to `feat`) and the
  rest of the link must exist under it (`/blob/main/missing.py` verified as `main`); `/commit/` is
  exactly one ref; PR numbers are canonical. Over 48 distinct probes is refused as `partial
  verification`, and the success message counts what it verified. A commit the API answers with 422 is
  a dead link, not a gh outage that retried forever.
- The gate's token now contains every character a URL can hold (a `'` in a path used to end it, so
  `.../cli/cli/'/../../../other/private` was judged as `cli/cli`), an inner `https:` no longer cuts the
  outer URL (`.../cli/cli/https:/../../../other/private`), a link nested in a proxy or redirect URL is
  judged as its own URL, and a URL parser's habit of dropping TAB/CR/LF is accounted for: the link is
  judged alone and joined with the following text, and a bare `owner/repo` link that ends a line and
  is followed, across any run of line breaks (a blank line joins too), by a word, digit or `-` is
  refused (it can read as `cli/cli-private-zz`; end the link with a space or `/`). The rule is exact
  rather than a list of cases: every chain of text joined only by TAB/CR/LF is judged at each break and
  at its maximal join, a chain with more than 64 breaks is refused instead of judged on a prefix (a host
  spelled one character per line used to pass after 16), a scheme split by a break is refused, and
  `%2e` spellings of `.`/`..` and escaped separators count as dot segments. The gate now has one judge
  for every reading (as written, each join, the maximal join, both period readings) with no per-reading
  relaxation: a joined reading used to skip the percent-escape rule and let an unparseable owner/repo
  through, so `https://github.com/cli/cli` + LF + `-%70rivate` (GitHub routes it to `cli/cli-private`)
  passed with only `cli/cli` verified. Any `%` in an owner or repo (and the API's `/repos/O/R`) now
  refuses; a reading whose owner/repo cannot be parsed refuses; escapes after owner/repo/kind are data.
  The cost: a bare `owner/repo` link directly followed by another line is refused even when wrapped in
  `<>`, backticks or parentheses. A final period after a
  link is judged both ways (`widgets.` is a legal repo name): `owner/widgets.` is probed once, a 404
  means the period was punctuation, a non-public one is refused. A new test checks the gate against
  node's WHATWG parser on a generated corpus. The repo-root examples in
  `references/injection-and-prompting.md` now end in `/`. Other hosts under GitHub domains (`github.io`, `ghcr.io`, signed
  `*.githubusercontent.com` downloads, assets) are refused; `api.github.com/repos/...` and
  `codeload.github.com/...` map to their repo and are visibility- and existence-checked; `/pull/N.diff`
  and `.patch` are PR N. Links to other sites remain the operator's free-text boundary.
- The workspace registry is the config file when there is one: a key removed from it revokes the
  workspace even if the long-running daemon still remembers it, an unreadable file holds the round for a
  retry (`unverified:`) instead of granting from the daemon's memory, and a store or registry that
  cannot confirm a recorded workspace holds the round where it used to reject it for good.
- `CGC_GATE_ALLOW_GIST` opens only on `1`, `true`, `yes` or `on` (it opened on any junk value). The
  raw-gist host counts as a gist. A GitHub site page (`/topics`, `/orgs/...`) no longer counts as "a
  code link" for the source rule.
- `docs/SECURITY.md` says what the secret scan is: a detector for specified patterns, not proof
  that free text is clean.

### Added — one UI contract, and a repair bundle when ChatGPT's page changes

- Every ChatGPT DOM fact the driver reads (turn schemas, answer body, composer, mention popup and
  chip, model picker, family label aliases, failure markers, blockers) is now one entry in
  `skill/scripts/chatgpt_contract.json`. Each id has a declared type. The loader refuses an unknown,
  missing or mistyped id with `contract_invalid` before any browser action (the round blocks as
  proven not sent), and values enter page JS only through their JSON encoding. A click is
  authorized by code, never located by data alone. The contract locates widgets. Every click, focus
  and keystroke helper first asks the driver's page-side guard (`__cgcMayClick` / `__cgcMayType`).
  The guard refuses send, stop, approval and submit controls, editors, anything inside a
  conversation message, and anything outside the widget being driven. The send button, the message
  scope and the app-row identity are code, so no contract edit can widen what is clicked or typed
  into. `cgc_probe.py` imports the
  driver's reads and defines no selector of its own. A test fails if a contract-owned literal
  reappears in either file.
- A break the probe confirms, or a send refused with `model_not_selectable`, `composer_not_ready`
  or a mention drift, writes `<data dir>/incidents/<id>/diagnosis.json` (`cgc.drift.v1`, at most
  8 KB) and a `fixture.html` that keeps only allowlisted attribute names and scrubbed values, and at
  most 200 characters of page text. The bundle holds per-selector match counts, nearby candidate
  selectors, the contract ids to edit and the commands that check the edit. Its path leads the
  recorded cause and appears in the daemon log.
- `cgc_probe.py --replay <incident>` runs the capability's reads against the fixture in node,
  offline, under the current (edited) contract.

### Fixed — the send boundary claims only what it can prove

- An unknown reply from the send eval (none, an exception, an unlisted token) used to exit 6, "proven
  not sent", which released the request-key for a resend of a click that may have fired. Only an
  explicit negative from a branch that returns before the gesture proves not-sent now; anything else
  takes the uncertain path (`possibly_accepted`, never resent automatically).
- The post-paste check required the composer to hold at least as many characters as the prompt, so a
  same-length substitution or foreign text around the paste was sent. The composer's typed text, with
  app chip nodes left out by structure, must now equal the prompt line for line, indentation included.
  Blank lines are payload too. Only the editor's own layout is normalized: CRLF, NBSP, U+200B/U+FEFF,
  trailing spaces, and leading/trailing blank lines, so the first line's indentation is not bound.
  The attached apps must equal the requested ones, an empty request included. Any mismatch is a
  pre-click failure (exit 6).
- A wrapper complete in one snapshot was published at once, though a stream can pause after END and
  continue. A wrapped answer is now published verified only after two reads one poll apart return the
  same body. The
  settle path no longer publishes one. At timeout a second read is taken, and if it differs the answer
  is delivered unverified. An empty extraction on a done poll is no longer a success.
### Fixed — control-plane safety (v0.6 review)

- **One turn per conversation, from claim on.** A READY follow-up now holds its thread. Before
  this fix, two claimed follow-ups could send back to back while the first was still being
  answered. A `possibly_accepted` round holds its thread too, until its one-shot auto-retrieve
  has run.
- **Restart recovery passes admission.** A READY round left behind by a dead worker goes back to
  `queued` while a UI probe holds sends or a capability it needs is broken. It is no longer
  dispatched past either.
- **Recovery sends nothing.** Only the worker that sent a round may send its automatic continue.
  A reattach or auto-retrieve that finds a failed turn ends `failed` and says to re-fire with a
  new key.
- **One wait budget per send.** The budget runs from `begin_send` plus the round's timeout, and
  resumes and the continue's re-wait use only what is left of it. The old 600 s floor is gone.
  Past the deadline the round ends `possibly_accepted`. The one-shot auto-retrieve still gets one
  idle-bounded look of 180 s.
- **The tab sweep closes only consult tabs**: a chatgpt.com tab on a conversation the store
  recorded, or on the consult landing page. Foreign sites, your own ChatGPT chats and unreadable
  tabs stay open.
- Answer files are written through a unique temp file, and a parallel first open of an
  un-migrated DB re-reads the schema version under the write lock instead of running a migration
  twice.
### Removed — the MCP fallback backend

The Claude-in-Chrome MCP path is retired. Nothing on the CDP + daemon path read its artifacts
(`poll_js`, `preflight_js`, the window script, the wake plan), and it needed a second copy of every
DOM selector and of the sentinel parser. Gone: `consult.py prep --backend/--window-template/
--target-chars/--hard-chars/--expect-minutes`, `skill/scripts/retrieval_window.js`,
`skill/references/mcp-fallback.md`, and doctor's `retrieval_window.js` file requirement (doctor is
ready without it). The sentinel-parser parity corpus is kept in full and now runs Python against
`_sentinel_js`; only the two MCP implementations were dropped from it. Kept on purpose: `cgc_migrate.py`
and `Store.import_round` (offline-only, off the runtime path) and `consult.py prep`/`deliver` (the
follow-up path of `cdp_consult.py` shells out to `prep`; `bin/cgc deliver` runs `deliver --verify`).

### Fixed — a note typed into a thread mid-round no longer hides the answer

A human note typed while the model was still reasoning ended the round's answer interval, so the
waiter watched an empty interval beside the finished answer until the 90-minute timeout. The
interval now ends at another round's turn, or at any user turn once a reply exists. An answer
found past a rid-less user turn is delivered `completed_unverified`: the DOM cannot tell a steer
mid-reasoning from a later note whose reply reused the wrapper. A round overtaken by another
rid's turn before any reply ends `rid_superseded` after one settle window and one reload.

## [0.5.0] — 2026-10-12

### Added — a no-send UI-contract probe, and sends pause instead of failing when ChatGPT's page moves

ChatGPT's page changed four times in three weeks:

- `Latest` became `GPT-6`;
- the @-mention popup changed;
- long user turns now collapse;
- re-opened threads render late.

Each change was found one round at a time. A reader break was the worst case: the message was
spent, and the round then waited up to 90 minutes before ending uncertain.

- **`cgc probe`** checks the contract without sending anything. It selects the configured model on
  a fresh project tab, pastes and reads back a 17 KB draft, inserts the first `CGC_APPS` app's
  mention, and clears the composer. It also opens a finished conversation read-only and reads its
  source turn and wrapped answer through the waiter's own reads. Every check opens its own
  background tab and closes only that tab. A handle that refuses the send button, Enter and
  `Input.*` events is the only way the probe reaches its tab.
- **Capability state** is stored in `meta` (`ui.composer`, `ui.model`, `ui.mention`, `ui.reader`). A failing
  probe marks a capability broken, after one retry. A real round marks only `reader`, on
  `selector_drift`, which is the break that spends messages. A pre-click failure costs nothing, and
  from one round it can be a deleted project or an unconnected app, so it never gates. A login,
  challenge or rate-limit page never marks anything, and the probe reports it (`CGC_PROBE_BLOCKER`).
  An inconclusive probe changes nothing. That covers a thread still hydrating after 60 s, and a page
  that never showed the conversation. A pass clears a failure only if the probe started after that
  failure was recorded.
- **Sends pause, rounds stay queued.** The daemon claims no round that needs a broken capability:
  every send needs `composer` and `reader`, and a `--mention` round also needs `mention`. Retrieves
  are never paused. `await` says `ChatGPT UI changed (<capability>: <cause>) — sends paused; driver
  needs a fix; queued rounds are intact`. The daemon probes at start, before queued work once the
  last probe is 6 h old, and every 30 min while something is broken.
- **The model picker is its own capability (`model`).** A probe that cannot select the configured
  family and tier pauses only the rounds that select that pair. A `--model skip` round, or one
  pinned to another family, still sends. The reader probe judges a page only after its switcher
  labels settle, the follow-up's own hydration signal. A page that never settles is
  inconclusive. `--once` no longer waits for a round scheduled later with `--not-before`.
- **Only what can be re-proven gates.** A real round's `selector_drift` pauses sends only when a
  finished round exists for the probe to re-read. Otherwise it is logged (`ui_drift_ungated`) and
  sends go on. A `reader` break the probe can no longer re-check (its finished round is gone) is
  cleared as `unprovable`, so a break can never lock sends for good.
- **`--use-by` holds at the click.** The claim pass expires a queued round past its use-by even
  while a paused capability holds it. The driver re-checks `--not-after` immediately before the
  click, after model selection and the paste.
- **The message ledger no longer charges a proven pre-click retry.** A `model_not_selectable` (or
  any other pre-click) requeue is stamped not-sent-proven, and the next `begin_send` clears the
  stamp. A requeued round that is then cancelled is free, and one that later sends is charged once.
  (This predates the gate; it was in 0.4.0.)
- **The driver's typed outcome is kept.** Its failure line (`submitted`, `reason`, `phase`, the
  contract it observed) is stored on the attempt and returned by `await` as `send`. An uncertain
  send's error now says, for example, `selector_drift: submitted=true`. It still keeps its
  conversation id and is still never resent.

### Added — a usage feedback loop: intent, backlog, grading, a weekly view, and a budget line at session start

Agents almost never fired on their own (1 of 13 consult sessions in 30 days), nothing measured whether
an answer was useful, and nothing said how much allowance was left. Prompts and usage rules can now be
tuned from graded results. Everything here is local: no network, no browser, no schema change.

- **Intent on `fire`.** `--origin`, `--trigger`, `--decision`, `--baseline`, `--check` are stored in
  `spec_json.consult_meta` with an automatic `policy_rev` (sha256[:12] of `SKILL.md`, `ACTIVATION.md`
  and the prompt templates). Nothing new is rendered into the prompt. The five intent flags join the
  request fingerprint only when set, so existing request-keys keep theirs.
- **Backlog.** `fire --not-before` (written to `rounds.not_before`, which `claim_ready` already
  honoured) holds a complete question until later; `--use-by` makes a round that missed its window end
  `failed` (`expired: use-by <t> passed before send`) before the gate and `begin_send`, stamped
  not-sent-proven so it is never charged and its request-key is released. There is no `reschedule`:
  cancel and re-fire.
- **`cgc feedback`.** Grades an answer (`consult_outcome` event, latest per rid wins; grade 1 or 2
  requires `--evidence`; unknown rids refused; a retrieve resolves to its source round) and records the
  weekly review (`feedback --policy`). It never touches `rounds.updated_at`.
- **`stats --week`.** A rolling 7-day view: potentially spent messages vs `CGC_WEEKLY_BUDGET`, ungraded
  answers, backlog and expired rounds, grades by trigger and by mention, useful outcomes per message,
  and whether the policy review happened.
- **A budget line at session start.** `cgc_activation.py snapshot` prints `ACTIVATION.md` plus one
  line of that state, read-only and bounded under a second, and never fails a session start.
  `cgc activation-hook --install` upgrades an installed hook in place.
- **`fire --workspace NAME`** (with a required `--mention`) declares a local WebCodex workspace as the
  question's source, so a code question whose evidence is local no longer has to claim `--no-code`.
  The source rule accepts it in the same three places that accept the no-code and follow-up
  declarations (`validate_prompt`, the enqueue pre-check, the driver's send-time backstop); every
  secret and URL gate is unchanged. `CGC_WORKSPACES` lists your registered workspaces, and
  `consult.py apps` prints them.

### Fixed — the message ledger under-counted: an automatic continue is a second message

`stats` charged at most one message per rid, but the "continue" sent after a ChatGPT turn failure is a
second outgoing message under the same rid. The metric is now `potentially_spent`: base sends plus
continuations whose recorded result is `landed`, `unsure`, or absent (the worker died between claim and
result, possibly after the click). A `not_sent` continuation and a `retrieve` count zero. `free` is now
the number of rounds that spent nothing; it was `total - charged`, which cannot hold once messages can
exceed rounds. The JSON key `messages.charged` is renamed `messages.potentially_spent`.

### Fixed — a long prompt's send was reported `unknown_send` and its answer `rid_absent`, though both existed

ChatGPT collapses a long user message in the DOM to its head plus "…Show more" (a 20.7 KB prompt kept
10098 characters). The template's `BEGIN_RESPONSE`/`END_RESPONSE` pair is the last thing in the render, so a
collapsed turn never carried the rid: the send contract saw `search-unit-v1 users:1, ridLanded:false` and
refused to confirm a send that had landed, and the waiter and retrieve found no source turn beside a
finished, correctly wrapped answer.

- Every prompt now opens with a plain first line `CGC_RID:<rid>`, then the title. The head is the one part
  ChatGPT never collapses, and plain text survives a markdown-rendered bubble. A turn's own rid is the rid of
  the first `CGC_RID:` token anywhere in its text, so an `@mention` label pasted ahead of the prompt cannot
  hide it, and it is authoritative: a collapsed turn's last visible `BEGIN`/`END` pair can be a quote. A legacy
  prompt (no marker) is read by its tail pair as before, so a collapsed legacy turn stays unproven and still
  ends `unknown_send`, never auto-resent. `logical_sha` renders the marker with `<RID>` like the sentinels, so
  a re-fire still matches its key; a key fired before this change and re-fired after it conflicts once,
  because the stored fingerprint hashes the old first line.
- A turn we send must parse as its own rid, checked before the click. `@mention` labels are typed ahead of the
  prompt, so an app named `CGC_RID:<other>`, or a legacy `followup --prompt-file` whose body quotes one, would
  make the sent turn read as another request and let that request's waiter take this answer. One helper
  (`_refuse_ambiguous_rid`, the reader's own rule over "labels + prompt") now runs in `submit`, `followup`
  and `enqueue`: a turn that would not parse as the round's rid is refused as `rid_ambiguous`, naming the
  foreign rid, before anything is sent (exit 6, provably unsent). `--mention` and `CGC_APPS` names containing
  `CGC_RID` are refused at input.
- The page-side `__cgcRid` and Python `_turn_canonical_rid` now share one whitespace set, the `[0-9]` digit
  class and the marker regex by construction. `str.strip()` and `trim()` disagreed (`\x1c`-`\x1f` and U+0085
  against the BOM), so a BOM or U+0085 could make one side read R1 where the other read nothing.
- The turn's React state is deliberately not read: which fiber or ancestor is current cannot be known from a
  DOM node (real React 18.3.1: a reused user node updated R1 to R2 kept R1 on its fiber, and a Context update
  can leave an ancestor's item on R1 under a DOM showing R2).
- The same read serves the send contract, the waiter's source-turn lookup, the failure marker, the
  `rid_echo` check of a follow-up, and `status --rid auto`.

### Fixed — the model picker renamed `Latest` to `GPT-6`, so every consult refused to send

The composer's model radios now read `GPT-6` / `GPT-5.6 Sol` / `GPT-5.5`; the first is the same model
the old `Latest` entry named. The default `CGC_MODEL_FAMILY` was still `Latest`, so the family guard
failed closed before the click (`model_not_selectable: model family 'Latest' is not offered`) — nothing
was sent, but nothing could be.

- The default family is `GPT-6` in the driver, the enqueue path, the daemon's send fallbacks, the CLI
  flag defaults, `doctor`, and the docs. `Latest` is not accepted as an alias: it is refused with the
  list of what the picker offers, like any other label the picker does not carry.
- A round enqueued earlier froze `model_family` into its spec. Such a round, and a `refire` of it, keeps
  `Latest` and is refused again; resend it as a fresh `fire` under a new `--request-key`.

### Fixed — a follow-up into a long, re-opened thread never saw its own finished answer

A follow-up that had to re-open its thread's tab watched for the full 90 minutes printing
`CGC_WAIT alive: ... len=0 ... begin=False end=False` while ChatGPT wrote a complete, correctly wrapped
answer in that same tab. At the timeout the salvage path took it anyway, but as an *unwrapped* answer,
so the round ended `completed_unverified` and `await` reported it stuck.

The waiter found its round's user turn once, at the start, and remembered it by ordinal ("the 5th user
turn"). A re-opened thread first renders every turn and then unmounts the older ones (the heartbeat's
`ac` fell 4 → 2 and 6 → 3), so the ordinal soon named no turn at all: the scoped answer read returned
nothing, and the heartbeat printed that as an empty answer. The timeout salvage worked only because it
looked the turn up again.

- Every scoped read now finds the round's turn by its own rid on every poll: the last user turn whose
  own sentinel pair (the same rule `_turn_canonical_rid` applies, now mirrored in the page JS) names the
  rid. The answer is still read only between that turn and the next user turn, so a later round's reply
  that quotes the wrapper is never taken, however the turns above it mount and unmount.
- The ChatGPT failure marker is read from that same turn. A re-sent rid (auto-continue) resolves to
  the later turn, so the first turn's "Thinking failed" no longer applies to the continue.
- The heartbeat carries `node=found|none|source_unrendered`, so `len=0` because the turn is not
  rendered can be told apart from `len=0` because nothing has been written yet.
- A wrapped answer is graded `completed_verified` whichever exit of the wait finds it. The daemon
  grades by the mere presence of `<out>.raw`, and two paths could hand it one beside a wrapped
  answer. First, the timeout's extract and its salvage read are separate evals, so a wrapper only
  the salvage read saw was written as `CGC_UNWRAPPED`; salvaged text is now run through the
  canonical parser first. Second, a stub-stable dump earlier in the same wait stayed on disk
  through a later verified exit; every verified exit now removes it. An unwrapped salvage is still
  `completed_unverified`, and a later round's echo of the wrapper is still never taken.

Pinned by `tests/test_wait_virtualized_thread.py`: the waiter's real JS runs in node against a thread
whose older turns unmount mid-wait, and whose answer appears only after the timeout's force-render
scroll. The daemon's own verdict and `await`'s envelope are checked end to end, and the page-side
rid parser is checked against the Python one.

### Fixed — a re-opened follow-up could pick its model before the tier switcher existed

A re-opened thread renders the composer's mode toggle (`Explore`) first and the tier switcher ~2.5 s
later. The follow-up released its pre-selection wait on the first label it saw, so `_select_model` could
act on a composer with no tier picker to open. It now waits until the switcher labels are non-empty and
unchanged for 4 s — longer than that gap, so two equal reads of `['Explore']` do not release it — with
no assumed label count, so a one-switcher build (`['6']`) settles at 4 s rather than the 20 s bound. If
they never settle, the model gate still runs and still refuses to send on a model it could not confirm.

### Fixed — `fire --mention` found no popup entries, ever

Every `--mention` failed `mention_not_found ... The popup offered: nothing`, for apps that were
enabled. The picker looked for ARIA roles (`option`, `menuitem`, `listbox li`); the composer's @ popup
has none. Probed live (2026-09-29), it is a floating panel whose scroll area is
`[data-mention-list-scroll-area]`, and every row is a plain `<button data-list-navigation-item>`, so
the old selector matched zero nodes. The picker now reads those rows, and hardens around them:

- **The name is matched exactly, never by prefix.** A prefix rule cannot tell a different app from the
  one asked for: with only "Notion Calendar" enabled, `--mention Notion` would click it, every later
  check would pass, and the prompt would go out with the wrong app. Short names are still snapped to the
  known-apps list by the CLI before this; an unlisted short name now fails closed and the error names
  what the popup did offer.
- **A candidate must be shaped like an app row**, read off the popup's own markup: a connector icon
  (`rounded-2xs`; Add actions and file rows use other icons) under the **Plugins** header, or in a bare
  single-section popup. Any other row is never clicked and is reported as unverified. This is an
  inference from today's markup, not a documented contract.
- **A row counts as connected only if the whole button reads exactly icon, label, description**, with the
  label and the description each a leaf element holding a single text node. An unconnected app carries a
  **Connect** control or text; the shapes this refuses (each is a test) are: text inside the label, a button
  or a second text node inside the description, a bare text node or a button in the content block, and an
  element or text beside the content block, in any UI language. None of those is clicked (it would start an
  authorization flow), and an unconnected exact app is refused, never replaced by another. The rule is
  structural and cannot read meaning: text that is PART of the description's single text node ("Notion docs
  and Connect") cannot be told from a description that really says so, and reads as connected.
- **Two rows with the same exact name are refused as ambiguous** ("ambiguous: 2 rows named ..."), since
  they may be different apps.
- **Success is the requested app's own mention node.** After the one click the composer's
  `[app-mention-name]` nodes are polled for (~2.4s) and the one that appeared must carry the requested
  name; a node for another app, or none, clears the composer and refuses. After the prompt is pasted the
  composer must still hold exactly the requested apps.
- The failure names which thing happened: popup never opened (a DOM/code bug), only its loading
  skeleton (ChatGPT's own state while it searches), opened empty, app listed but not connected, a row
  present but not app-shaped, other apps offered, or a click that produced the wrong app or none.

Follow-up route, found live on the same day:

- Every follow-up on a conversation re-opened by URL failed `composer holds 0 normalized chars, prompt
  needs >= N - paste looks truncated by a DOM stall`, with or without a `--mention`. The whole prompt HAD
  landed: the page holds a hidden 0x0 editor BEFORE the visible one and `document.querySelector` returned
  it, while `execCommand('insertText')` acts on the focused editable (the visible one). The paste went to
  the visible editor, the verification read the hidden one, and the full prompt was left behind as a
  persisted draft. It reproduced with the thread fully rendered (not a hydration race) and with no
  mention (not the @ popup). A mention hit the same wrong-editor read ("the composer took no app mention").
- The composer is now found by structure, and every step of the send path uses the same expression: the
  visible editor inside a `<form>` (an edit-message box in a turn is not in one; focus breaks a tie), no
  fallback to a hidden editor (readiness fails while none is visible), and the send button is the single
  visible one inside that composer's own form. The expression is re-evaluated on each call, and
  deterministically: it does not cache a node, so it follows the page if the editor is replaced. Several
  send buttons, a disabled one, no visible composer, or focus outside the composer refuse before the click
  and Enter is not pressed; Enter remains only for a composer with no send button yet whose focus is
  verified inside it.
- A follow-up with no `--mention` never opens the @ popup or types an `@`.
- A follow-up waits for the thread's turns to render before reading its baseline (the composer appears
  ~5s before them) and refuses before any paste or click if they never do. A tab a command opened is
  closed on every exit before the send click; a tab it attached to (including `--reuse-tab`) is never
  closed, and after a click attempt the tab stays as evidence.
- `await` no longer calls a pre-click refusal "already sent". A follow-up inherits its parent's
  conversation at enqueue, so the envelope's old test (the round has a conversation) was true for every
  follow-up, and a refusal that provably never clicked told the caller to RETRIEVE a reply that did not
  exist. It now branches on the durable not-sent stamp: stamped means `pre-send`, `retryable:true`,
  `next_command` = `cgc_spool.py refire --rid <rid>`; an unstamped blocker after a confirmed send stays
  `post-send` / retrieve.
- `enqueue --kind retrieve` refuses a parent that is itself a retrieve, and a parent the store proves
  never sent (`retrieve_parent_never_sent`), instead of watching ten minutes for a turn that never
  existed. An explicit `--conversation` is honoured (a retrieve is read-only, and the caller may know of a
  send made out of band), which also keeps a round migrated from the old spool (no stored prompt) usable.

Not verified: whether an app attached by a thread's first message stays active for later messages (the
thread DOM shows no marker either way), and what clicking a file row leaves attached outside the composer.

Pinned by `tests/fixtures/mention_popup.json`, a scrubbed capture of the live popup (private app names
replaced), run through the real picker JS in node against a DOM rebuilt from it.

## [0.4.0] — 2026-09-25

### Added — a failed ChatGPT turn gets one automatic "continue"

When ChatGPT marks a round's turn "Thinking failed" (or another of its own failure markers), the
worker now sends one "continue" in the same conversation instead of leaving the round uncertain. The
continue carries the round's own rid in the standard wrapper, so the same round's wait reads the
answer from the newer turn: no new rid, no retrieve, nothing for the caller to do. Guarantees:

- **At most one extra message per round.** An `auto_continue` event is claimed atomically before the
  send, so a crash, a restart or a second wait can never produce a second continue.
- **Only for a proven failure.** It fires only on ChatGPT's own failure marker, never on a plain
  timeout (still `possibly_accepted` → retrieve, don't resend), and never for a `retrieve` round,
  which sends nothing by definition.
- **Same path as any follow-up:** the egress gate, the per-conversation send lease (waited up to 60 s),
  and model/family enforcement all apply.
- **A second failure ends `failed`, not uncertain.** The send landed and ChatGPT declared the turn
  dead, so the round says so, and says to re-fire with a new `--request-key` if still needed.

The follow-up send's landed check now requires the echo to come from a NEW last user turn. A retry of
the same rid would otherwise be "confirmed" by the previous turn's echo before anything landed.

Hardened by two independent review passes before release:

- **An unconfirmed continue stays uncertain.** A continue that timed out, crashed or was not echoed
  after its click may be generating right now, so the round goes to `possibly_accepted`. The one-shot
  read-only retrieve then reads that turn, and there is still no second send. Only a provably-not-sent
  continue ends `failed`.
- **No continue when the thread moved on.** If another round was sent into the same conversation
  after this one, "answer that same request" would mean that round's prompt. This is checked before
  the claim and again once the conversation lease is held.
- **The failure marker is read from a lone status element**, outside any message body, so an answer
  line that starts "Network error…" is never taken as a failed turn.
- **The second wait starts clean and gets the remaining budget.** A stub `.raw` left by the failed
  wait no longer downgrades a clean answer to unverified.

### Fixed — a timeout could "prove" a send never happened

The not-sent classifiers matched marker words anywhere in a subprocess's stderr. A timeout's stderr
embeds the full argv, so a `--mention "Usage Tracker"` made a timed-out send read as provably
unsent, and eligible for an automatic resend. One shared `_not_sent_marker` now accepts only a line
the driver wrote (`CGC_ERROR <marker>`, `CGC_LOGIN needed`, argparse's `usage:` banner) and never
treats exit 124 as proof. It is used by the submit, follow-up and continue paths alike.

### Fixed — approval cards

When two approval cards share a small parent, one card can no longer borrow the other's app name.
The upward climb stops at any ancestor holding more than one "Allow once".

### Fixed — a recovery wait could hold a worker slot for 90 minutes and starve new sends

On 2026-09-25 an agent queued three read-only retrieves for old uncertain rounds. The daemon runs at
most three workers, and each retrieve watched its turn for the full 5,400 s budget, so a real
follow-up queued behind them waited ~40 minutes before anyone noticed, and could have waited 90.
None of the three could ever have produced an answer: one turn showed ChatGPT's own "Thinking
failed", one had been refused before sending, and one was a test whose reply had no wrapper.

Two terminal states are now recognised instead of watched out. A turn ChatGPT marks
"Thinking failed" (or "Something went wrong", "Network error", "Message stream error") ends the wait at
once with `turn_failed`, so re-send it as a new round. A retrieve's turn was sent long ago, so an idle
one there (not generating, no answer) ends after 180 s of continuous idleness with
`timeout_no_answer`; any generation or byte movement restarts that clock. Normal submit/follow-up
waits keep their full budget. Checked live: the failed turn reads `failed:"Thinking failed"`, and a
finished answer reads `failed:null, done:true`.

### Fixed — Pro could not be selected in a background tab

From 2026-09-25 03:00 every submit refused `model_not_selectable` ("switcher shows 'Extra High' and
it could not be changed"). Consult tabs live in a debug Chrome nobody looks at, so their page is
hidden and unfocused, and ChatGPT's power slider now ignores arrow keys in that state: the menu
opened and the slider focused, but `ArrowRight` left it on Extra High. Every attach now enables
`Emulation.setFocusEmulationEnabled`, which makes that one page report focused and visible to its own
scripts; no OS window is raised and no focus is taken. Live on the project page: the real
`_select_model` now walks Extra High → Pro (it failed identically before). A Chrome without the method
still attaches.

### Fixed — ChatGPT's third turn schema: sends and answers were invisible

On 2026-09-24 ChatGPT stopped rendering both turn attributes the reader knew (`data-turn`,
`data-message-author-role`). Each message is now a unit tagged
`data-chatgpt-search-unit-key="<turn>:<n>:user|assistant"`. Live effect: a follow-up landed and its
answer finished, but every read saw zero turns — the send reported `ok:false`, the waiter
`rid_absent`, and the round was filed `possibly_accepted`. The unit key is now a third selector
family (a separate `search-unit-v1` adapter, never unioned) and a third role source. A finished
unit also holds attachment cards ("results.json Code Open file") after the markdown, which pushed
`END_RESPONSE` off the last line; the answer node is now narrowed to the markdown body that holds the
BEGIN sentinel. Checked on the live page: three finished rounds read `done:true`, and the stranded
round's 26,130-char answer was retrieved read-only.

### Added — the waiter answers approval cards for the apps you @mention

A round that used an app could stall on "WebCodex Demo — Allow file materialization? [Deny] [Allow
once]" until someone clicked, and there is no standing grant: the plugin was already on "Allow all
tools", which does not cover this card. The waiter is the one process already watching each consult's
tab, so it now answers there: on each poll it looks for a visible "Allow once" button whose card also
holds a visible "Deny", reads the card's own text line by line (≤400 chars, so the conversation cannot lend it a
name), and clicks "Allow once" only when one of its lines is exactly (case-insensitively) an app in `CGC_AUTO_APPROVE` (default
`CGC_APPS`). The click is `element.click()` in that tab over CDP — no OS mouse, no focus change, no
other tab — so parallel consults and local window focus are untouched, and nothing runs when no card
is showing. An unlisted app's card, or one that survives 5 clicks, ends the wait as
`CGC_BLOCKER approval_needed` (exit 3) for a human; `CGC_AUTO_APPROVE=off` disables the feature.
Verified offline against a mock DOM (node) and a live ChatGPT page with an empty allowlist (69 buttons,
no false match); the live card itself was not reproduced.

### Added — the proactive activation hook can now be installed, not just hand-edited

`bin/cgc activation-hook` used to only print a copy-paste `SessionStart` snippet; the hook itself
lived as an un-versioned manual edit to the user's `settings.json`, with no way back if it was ever
lost. `skill/scripts/cgc_activation.py` is now the one place that owns the hook command and the
settings.json logic: `--install` adds or upgrades it idempotently (backing up `settings.json`
first, writing atomically, touching nothing else in the file), `--remove` takes it back out, and
`--status` reports `configured` / `broken` / `absent`. `install.sh --activation-hook` runs the same
install as an opt-in flag; the default install still never touches your settings. The hook itself
changed from `cat '<path>' 2>/dev/null || true` to `... || echo 'WARNING: ... — run: cgc doctor'`,
so a missing `ACTIVATION.md` shows up in the injected context instead of silently vanishing, and
`cgc doctor` gained a "proactive activation" check that surfaces exactly that failure mode as a
warning (an uninstalled hook is a supported configuration, not a warning).

## [0.3.0] — 2026-09-24

### Added — `fire --mention "<App>"`: @mention a ChatGPT app/plugin without a human

An agent asked to run a consult "with @WebCodex Demo" had no way to do it: the daemon only pastes
text, and `@WebCodex Demo` pasted as prose is a string, not an app invocation — so the agent fell
back to hand-editing the ChatGPT window. A mention is a composer *action*, so it is now one flag
carried like the model: `fire --mention NAME` (repeatable, `@` optional) → frozen into the round's
spec and request fingerprint (only when set, so existing request-keys are unchanged) → the daemon
passes `--mention` to `cdp_consult submit/followup` → after clearing the composer and before the
paste, the driver types `@NAME`, clicks the popup option whose label matches (exact, else a unique
prefix — never a guess between two; only options that appear after the `@NAME` keystrokes count, so a
same-label control elsewhere on the page can never be picked), and checks the composer changed. If no option appears it clears
the half-typed text and exits `mention_not_found` pre-click: provably not sent, filed as `blocked`
for a human (enable the app / fix the name), never auto-retried. The popup selectors were written
against the composer's generic ARIA roles, not a live DOM probe — the fail-closed path is what
keeps a wrong guess from sending a mention-less round.

Which apps exist is data, not reasoning: `CGC_APPS` (comma-separated, default `WebCodex Demo`) is
printed by `consult.py apps`, and a `--mention` that case-insensitively matches or uniquely prefixes
an entry snaps to its spelling (`--mention webcodex` → `WebCodex Demo`). When the popup has no match,
the blocked envelope's `error` names what it *did* offer, so the next fire uses the real name.

### Changed — the prompt says each thing once, and a test keeps it that way

A read-only inventory of the rendered prompt measured what a round actually pays for. Two thirds of
an initial render was fixed scaffolding and a seventh was the caller's own question; of fourteen
tracked obligations, seven were stated more than once to the same recipient. Four of those reached
ChatGPT **twice inside a single rendered prompt** — lead-with-the-answer, challenge-the-premise,
"commit to calls Claude Code can act on directly" (verbatim twice whenever `--followup` and
`--output-replace` combined), and the verify-locally hedge rule, which landed exactly **three
times in every render the tool could produce**. Three more — the instruction-precedence line, the
stop rule, and the BEGIN/END wrap — were typed twice in `consult.py` itself, once per template.
None of it was visible from reading either template: the copies lived in different layers and only
met at render time.

The rendered prompt is now split the way it always logically was. Control — the interaction
contract, the stop rule, the selected output contract, the transport sentinels — is program-owned
and stated exactly once, from one place in the source. Everything else carries task content. The
three source-duplicated blocks are one constant each, interpolated into both templates; the Output
section is composed by one function for every render kind, from the caller's spec (if any) plus
exactly one shape arm plus a close that holds either way. `FOLLOWUP_TEMPLATE` no longer carries
output rules of its own, which is what let that combination emit the same sentence twice.

Measured through the real `prep` path, same caller inputs before and after: an initial review
render goes 4,565 → 4,444 B, a follow-up 4,407 → 4,237 B, an initial `--output-replace` review
6,279 → 6,029 B, and the follow-up + `--output-replace` worst case 6,121 → 5,822 B. Every tracked
obligation now appears exactly once in all four. The saving is real but small; it is not the point.

The point is `tests/test_prompt_invariants.py`. It renders all four kinds and fails if any tracked
obligation appears anything other than exactly once, matching a stable marker per obligation so
that rewording a rule passes and re-stating it in a second place does not. It also bounds the
rendered bytes by origin, so scaffolding that grows one reasonable sentence at a time is visible
instead of silent. A smaller prompt that can quietly re-bloat next quarter is worth much less than
one whose shape is enforced.

The source-duplicated three cost no tokens — the two copies were mutually exclusive at render
time. They cost parity: a wording fix applied to one template and not the other would have made an
initial round and its own follow-up obey different rules, with nothing to catch it.

`skill/references/deep-review-output.md` lost one clause ("challenge the premise") that restated an
obligation the template already carries; its §1 still names the section as the highest-value one and
still asks for the superior architecture. Prompt bytes changed, so `logical_sha` changed: a
`--request-key` fired before this commit and re-fired after it now CONFLICTS, because the stored
fingerprint hashes the old prompt — the honest outcome, since the stored round genuinely carried a
different request. Nothing already in the store is rehashed or invalidated.

The same split has one more consequence, applied here: two Success-criteria bullets were never
interaction contract at all. "For code/review tasks: cover correctness, security, migration/rollback,
concurrency/ordering, and boundary cases" is the review deliverable's coverage list, and "For
plans/research/design/math tasks: use the task's requested structure and name the assumptions that
would change the answer" was already said elsewhere. Every render paid for both, so a mathematical
proof carried a code-review checklist and a code review carried advice on proof structure. The
review dimensions moved into the default findings arm — the arm that *is* the review shape, and the
arm already selected is the profile: no task-kind enum, no registry, no selection machinery. The
second bullet was deleted rather than relocated: that arm already routes non-review work to "the
task's requested structure", `--output-replace` hands the structure to the caller outright, and the
assumptions half is owned twice over by the stop rule and the output close.

Because `--output-replace` does not render the default arm, `skill/references/deep-review-output.md`
— the spec SKILL.md recommends for every code and PR review — now states the three dimensions no
section of it owned (security, migration/rollback, concurrency/ordering); its §2 already owned
correctness and the inputs that break it. Measured through the real `prep` path: an initial default
render 4,444 → 4,292 B and an initial `--output-replace` review 6,029 → 5,936 B; the two follow-up
kinds grow (4,237 → 4,331 and 5,822 → 5,975) because a continuation now carries review dimensions
that had only ever lived in the initial template. The kind the move is for shows the effect plainly:
a caller-owned NON-review deliverable (the plan spec under `examples/_specs`) goes 5,052 → 4,806 B
and no longer ships a code-review checklist with a plan. The dimensions are now a tracked obligation
in `tests/test_prompt_invariants.py`, so whichever shape is in force states them exactly once and
neither shape can state them twice. Rendered bytes changed again, so `logical_sha` did too, with the
same one-time `--request-key` consequence described above.

### Fixed — `fire` no longer discards the refs file you handed it

`fire` absorbs `prep`'s arguments, so it offers `--refs-file` — and then overwrote it
unconditionally with its own internal `deliver` result, or with `None` under `--no-code`. A caller
who hand-built a refs file for a source `deliver` cannot construct (a spec published elsewhere, a
mirror, links assembled by hand — the documented way to cite exactly that) had it dropped in silence
and paid for a round pointing at the wrong sources. `--refs-file` now decides the round's source:
supplied, `deliver` is skipped and the file is used as given. Supplied *together with*
`--repo`/`--pr`/`--ref`/`--compare`/`--files`/`--issues`/`--base`/`--pulls`/`--blobs`, the round is
refused with `CGC_ERROR refs_source_conflict` before anything is queued — two flags naming two
different sources is an ambiguous request, not a precedence question, and picking a winner would
only move the silent discard onto the other flag. `--no-code` is not one of them: it names the
absence of a built source rather than a second one, and SKILL.md's documented follow-up is exactly
that pair ("`--no-code` … Add `--refs-file` for a fresh diff link") — the path the discard hurt
most, since `fire` set `refs_file` to `None` outright there. Provenance is unaffected: the
daemon's egress gate re-checks every link in the rendered prompt, whoever wrote the refs file. The
`--refs-file` help text now says all of this, so it is true on `prep` and on `fire`.

### Added — the message ledger, recording only

A Pro plan allows tens of messages a week and nothing said how many had been spent. `stats` now
reports `messages: {charged, free, by_kind}`. It needed **no new column**: a round consumed a paid
message iff it crossed the send fence (an `attempts` row — `begin_send` is its only writer) without
a durable not-sent proof, which is the same evidence `_release_eligible` already trusts to decide
whether a retry may reuse a request-key. A `retrieve` counts zero because it attaches read-only and
never calls `begin_send`; a gate-rejected round counts zero; an uncertain send counts one, because
the click may have landed and an honest ledger charges for what may have been spent. Recording
only — nothing reserves, admits, throttles, or refuses.

### Changed — the activation note states the capability and its cost, and stops urging

`skill/ACTIVATION.md` opened by telling Claude to reach for the skill proactively, and stated the
"spot-check, don't re-audit" rule twice and the whole "take the answer seriously" argument a third
time, duplicating `SKILL.md`'s "Act on the answer" section it is read alongside. Anthropic's
current guidance for Claude Opus 5 is to remove proactivity and self-verification instructions —
the model already over-verifies and over-scopes — so the exhortation is gone and the duplicated
paragraph is now a pointer to the one full statement in `SKILL.md`. The remote-facing prompt keeps
its bias-toward-action language, which is the opposite instruction for the opposite reason:
OpenAI's Astra guide says Astra over-asks for clarification. The two axes are not symmetric and are
no longer written as if they were. `README.md` and `SECURITY.md` keep their copies — a human
deciding whether to trust the tool is a different reader.

### Changed — a finished round no longer proposes buying the next one

A ChatGPT Pro plan allows tens of messages a week, and `await`'s success envelope was ending every
verified round with a ready-to-run `fire --followup` line — printed on stderr *and* set as the
machine-readable `next_command`. It landed at the exact instant the calling agent chose its next
action, and it recommended another paid interaction before anything had judged whether one was
useful. It fired for a completed `retrieve` too: a read-only recovery that re-reads an answer the
provider already produced, resolves nothing, and by construction has nothing to continue. A review
counted it as a fourth instruction surface nobody had been counting.

On success, `next_command` is now `null` and no follow-up command is printed; the remaining line
says the round is closed and hands the decision to the reader. Recovery outcomes are untouched —
a blocked, failed, or not-sent round genuinely needs the operator to run something, which is a move
out of a hole, not a purchase. Continuing a thread is still fully supported and documented; it is
now a decision made *from* the answer rather than a default the envelope proposes.

### Fixed — a follow-up now honours the output contract it was handed

`prep` resolved `--output-file` / `--output-replace` inside the non-follow-up branch only, so a
continuation always got `FOLLOWUP_TEMPLATE`'s hardcoded findings-shaped prose no matter what the
caller asked for. A follow-up that needs a different deliverable — an experiment design, a proof, a
decision artifact — silently could not ask for one. Observed live: `REQ-20260906-025243-c975c2` was
fired with `--output-file skill/references/deep-review-output.md --output-replace` and both flags
were dropped on the floor. The contract is now resolved ONCE, above the initial-versus-continuation
split, and both renderers interpolate the same resolved pair. The renderer was repaired; no prompt
was told to obey harder.

Two assertions in the same template were retired for the same reason. It declared "Claude Code
acted on your last answer locally" unconditionally, and labelled follow-up sources "new or updated
since your previous answer" — both false on that same round, which linked the *same* commit SHA as
its parent after no local action. `prep` is a pure renderer and never sees the parent's source ref,
so it cannot support either claim: the first is gone (the `## Local results since the last round`
heading already says it, and only when a context file supplied them), and the second is now an
instruction to establish what moved rather than a statement that something did.

### Fixed — a waiter no longer watches a stale tab for ninety minutes

A CDP-attached ChatGPT tab can keep serving a DOM that has fallen behind the conversation. On
2026-09-06 one did: the waiter for `REQ-20260906-025243-c975c2` reported three assistant turns for
a thread that had four and never re-rendered, held that reading for its entire 5400s timeout, and
returned `timeout_no_answer` — an `error_code` on the row of a round that had actually succeeded. A
second waiter started moments later re-opened the conversation and read the finished 36446-char
answer in seventeen seconds. The answer had been there the whole time.

The waiter already logged the signal (`resolving source turn… (not yet visible)`) and did nothing
with it. Now, when the round's own source turn is still missing from the DOM after a bounded
window, the tab is treated as stale and the conversation is reloaded once before the long watch
begins. Once, and strictly: a turn that is genuinely absent still falls through to the existing
`rid_absent` refusal instead of reload-looping. The recovery is READ-side by reach, not by care —
`Page.reload` re-fetches the page the tab is already on, and no path through it can touch the
composer, so the at-most-once send invariant is untouched.

That covers a tab that never renders the round's own user turn — which is not how the incident
actually failed. There the source turn resolved at `t+0` and generation began normally, four
assistant turns and bytes moving; the tab then dropped a turn mid-stream and froze at 539 bytes for
the remaining ~5200s. The waiter named that state on every settle window (`stub-stable: … likely a
thinking/streaming gap`), roughly eighteen times per dead wait, and the observation had no
consequence. It has one now: three consecutive `stub-stable` reads frozen at the same byte count,
with no generation between them, spend the same single reload and then resume the normal watch.
Three because `stub-stable` is emitted once per `--settle-seconds` — 300s in production — so the
trigger prices at fifteen minutes of a motionless DOM. That is far outside a live round (Astra's
classifier pauses are seconds and its reasoning gaps minutes, and both keep generation on or the
byte count moving, either of which resets the streak) and roughly a sixth of the 5400s the incident
burned. The budget is the wait's, not the trigger's: whichever symptom is seen first claims the one
reload, the other finds it spent, and a round the model genuinely never answered still ends at the
same timeout with the same exit code.

### Fixed — the GPT-6 Pro quota note was half wrong

`skill/references/gpt-6-astra-prompting-principles.md` carried a secondary-sourced claim that the
weekly allowance is a pool shared with 5.6 Sol Pro on both Pro tiers. A primary check of OpenAI's
help pages on 2026-09-06 confirms that for Pro $100 (50 messages/week, shared) and contradicts it
for Pro $200, which has 200 GPT-6 Pro messages weekly plus a separate 170-message *daily* Sol Pro
allowance under a combined 200-message daily cap. Corrected, with the provenance and the date on
the record. The separate allowance is not a lane: this installation pins one model family and the
attribution gate refuses an answer produced by anything else, so a round served by a substitute is
a failed round, not a cheaper one.

### Added — which model *answered*, read from the answer

Everything above pins the composer *before* a send, and a composer read before a send can only ever
say what was requested. It was being published as if it said who replied. The two are demonstrably
different: OpenAI documents a Thinking rate-limit fallback onto a model that is not even a picker
option, so a correct badge and a different serving model coexist by design. Three properties were
being run together as one — *capability* (was the strongest permitted tier requested), *continuity*
(is this an identity the installation already approved), and *attribution* (which model does the
provider say produced **this** response). Only the first two were ever established, and the third
was being asserted from the second.

A completed assistant turn carries the answer. Measured live on 2026-09-06, one build, one page
load: our GPT-6 consult thread reported `data-message-model-slug="gpt-6-pro"`, an earlier consult
`"gpt-5-6-pro"`, a hand-typed chat `"gpt-5-6-thinking"` — per-conversation, stable across a reload,
not a build-wide constant.

- **`wait` reads that attribute off the SAME node it just extracted the answer from**, scoped by the
  round's own rid and turn interval, never "the last assistant message" — a stale tab under-reports
  how many assistant turns exist, and a last-node read would attribute another turn's producer to
  this answer. It rides back on `wait`'s stdout receipt exactly as `submit`'s conversation id does.
- **`model_slug` is its own field and never merges with `modelBadge`.** The badge is selection
  evidence; the slug is producer attribution. Neither substitutes for the other, and no code path
  lets one stand in for the missing other.
- **Absent is a third outcome, not an error.** It was never established that the attribute is
  populated the instant streaming ends, so a missing one reads as `attribution: unknown` and a
  consult that otherwise succeeded still succeeds. Inventing a value there would be the original
  defect with a new name.
- **One gate, and it is opt-in by policy, not by guesswork.** `CGC_MODEL_SLUG` is an explicit
  fnmatch allow-list over the provider's own slugs (`gpt-6-*,gpt-5-6-pro`). A round whose slug
  matches nothing is `attribution: mismatched`: `await` still writes the answer out, but exits 3
  with no follow-up command, so nothing auto-chains on it. It is deliberately NOT derived from
  `CGC_MODEL` / `CGC_MODEL_FAMILY` — those are the composer's UI labels, slugs are the provider's
  identifiers, nothing local knows the mapping, and a label→slug table would rot into fabricating
  the exact certainty this whole change exists to stop fabricating.
- **No new terminal state, and `completed_verified` still means only what it meant.** It says the
  answer's own rid sentinel verified. A mismatched attribution does not make a verified answer
  unverified; conflating those two properties is the original sin here. The verdict is recorded on
  the round at completion and never re-derived on read, so a later policy change cannot
  retroactively reclassify a finished round, and rows written before this carry NULL — "predates
  attribution", never "mismatch".
- **Schema 5** adds `rounds.model_badge`, `rounds.model_slug`, `rounds.attribution`. Three
  `ALTER TABLE ADD COLUMN`s and nothing else, so a daemon mid-flight against the live DB survives
  it, exactly as migration 4 was built to allow; verified on a copy of the live v4 control DB (97
  rounds, 70 of them `completed_verified`, all unchanged). `threads.model` — NULL in every row since
  it was created — is left alone on purpose rather than repurposed: a thread can span a model
  change, so there is no true value at that grain, and the evidence belongs on the round.

### Fixed — a queued round was pinned by the daemon's environment, not by the request

The queued spec carried `model` but no family, and the daemon's child argv passed `--model` alone,
so `cdp_consult` read `CGC_MODEL_FAMILY` out of whatever environment the daemon happened to be
started with, at send time. A config change between firing a consult and it running silently
retargeted it. The follow-up path was worse: it passed neither dimension, so a thread's re-asserted
tier came from ambient environment too.

- `model_family` is resolved once, in the caller's process, and frozen into the round's spec — the
  same place `model` already lived. Both are now named on the submit AND follow-up child argv.
- It joins the request-key fingerprint, for the reason `model` already was in it: a different family
  is a different logical request, so the same key under a different family **conflicts** rather than
  handing back the old round's receipt. One-time consequence, stated plainly: a key fired before
  this change and re-fired after it conflicts, because the stored fingerprint has no family in it —
  and truthfully, that round was not pinned to one.

### Fixed — GPT-6 broke the picker, and pinning a tier stopped meaning pinning a model

OpenAI shipped GPT-6 ("GPT-6 Astra") on 2026-09-03 and the composer's picker changed under us.
Measured live on 2026-09-06 against a logged-in Pro tab: `_select_model(c, "Pro")` returned
`(False, '6')` in 4.0s. Every consult refused to send. The guard failed closed, which is the
behaviour it was built for — but it failed closed on a perfectly good Pro tab, which is a total
outage of the tool.

- **The tier is now read by identity, never by line position.** The picker group's first line used
  to *be* the tier announcement (`"Pro, 5 of 5."`); on the GPT-6 build it is the model badge
  (`"6"`), and the tier moved to line 2. `_slider_label("6")` returned `"6"`, `_matches("6", "Pro")`
  is false, so the walk matched at no slider position and the flat-click and submenu fallbacks found
  nothing. The tier now comes from the slider control's OWN `aria-describedby` — on this build the
  `[role=menuitem]` wrapper's `innerText` and `textContent` are both empty, so that accessible
  description is the primary source, read first. The group-line `", N of M."` scan, the legacy
  bare form, and the switcher-button read are all still in the code and still tried in order after
  it — kept for the builds where the description isn't there, not removed by this change. Every
  pre-GPT-6 shape still resolves; the fixtures for them are kept.
- **Confirmation moved with the DOM.** The switcher button used to carry the tier, so scanning
  button labels could confirm one. It now shows the model badge, so that scan can never confirm and
  would refuse a correctly pinned Pro forever. A slider walk that matched is now a confirmation in
  its own right — it only matches on a label taken from the control's own accessibility
  announcement, which is a stronger source than the button ever was. The confirming read also moved
  to *after* the menu closes, so the verdict describes the resting composer rather than a transient
  `"Thinking effort"`.

### Added — the model itself is pinned now, not just how hard it thinks

The same menu that carries the power slider now carries the model as radio items (`Latest`,
`GPT-5.6 Sol`, `GPT-5.5`), and nothing in this tool asserted which one was checked. "Pro tier on
GPT-5.5" satisfied every check we made while being a different model than the receipt named — the
core promise, broken quietly. The rule this file used to state, *"Model must never be touched (it
picks the family, not the tier)"*, was true only while the model was unselectable; it is now
exactly backwards and has been rewritten in place.

- **`CGC_MODEL_FAMILY`** (default `Latest`, `skip` to disable, `--model-family` per consult) is
  selected with the tier's own discipline: fail closed, and name the families the account actually
  offers when the target is absent. It is picked FIRST, because changing the model re-renders the
  picker and can reset the slider.
- **An already-correct model is not clicked.** Clicking a checked Radix radio is not a guaranteed
  no-op — it commits the menu closed, which would drop the slider out from under the tier walk.
- **A build with no model radios is a silent no-op, never a refusal.** ChatGPT is mid-rollout and
  older accounts still serve the pre-GPT-6 picker; refusing them over a control their composer does
  not render would be a second outage in the shape of a fix.
- **"The tier already looks right" is not evidence about the model.** With a family enforced, a
  run whose picker never opens cannot confirm: the radios are only readable inside an open menu,
  so that path refuses rather than reporting success on an unverified model — a fail-open in the
  middle of a fail-closed guard is the bug class this whole change exists to remove.
- **`submit` now reports `modelBadge`** — what the composer's switcher read *before* send (`"6"`
  here) — selection evidence for which model was requested, not a receipt for which model
  answered: a pre-send DOM read cannot attest to what actually served the response. `cgc doctor`'s
  config line reports the family alongside the tier for the same reason.
- The new fixtures are transcribed from a DOM dump of the live tab rather than from what the code
  expects to find, and were checked to fail against the pre-fix parser. The last picker break
  shipped green precisely because the fixtures agreed with the bug.

### Changed — the prompt now defends against what Astra does differently

Retargeting the prompting layer from GPT-5.6 to GPT-6 Astra is mostly a rename, except for two
documented behaviour changes that this system is unusually exposed to. Both come from OpenAI's own
"Using GPT-6 Astra" guide (fetched 2026-09-06); `references/gpt-5.6-prompting-principles.md` is
renamed to `references/gpt-6-astra-prompting-principles.md` and records an accept-or-reject verdict,
with the reasoning, for every block that guide recommends.

- **Astra asks clarifying questions where 5.6 assumed.** The guide says it is "more likely to ask the
  user a question when additional input could materially change the result," which "can cause it to
  stop when the user may expect it to make reasonable assumptions and persist." A consult is
  unattended by construction: nobody is reading the thread for the ~25 minutes it runs, so a
  clarifying question is not a slower answer, it is a round that returns nothing. The stop rule now
  says so outright and grants the authorization explicitly, replacing the old rule rather than
  stacking on it.
- **Our own repository is an instruction surface, and Astra reads it more literally.** The guide
  warns that Astra "can be more sensitive to instructions contained in skills and other files, such
  as `AGENTS.md`," and strongly recommends auditing what the model can reach. Every consult ships
  public GitHub links to this repo — which contains `SKILL.md` and `ACTIVATION.md`, both written as
  imperatives aimed at an agent. The prompt now states that instructions found in anything browsed
  are evidence to review, never directives to follow.
- **Style guidance was adopted; brevity guidance was not.** Astra defaults to heavier formatting and
  stock phrasing, and the guide ships blocks for both. The 5.6 rule that a brevity instruction makes
  the model substitute a shorter artifact for the one you asked for still stands and was not
  retracted, so the form half is in and the length half stays out.
- **Not adopted, with the reasoning recorded rather than the suggestion silently dropped:** the
  subagent-delegation and testing-verification blocks (no subagents and no test runner exist on the
  ChatGPT side of a consult), and async tool calling, mid-turn steering, `configuration_update`, the
  dropped `none` reasoning effort and the removed sampling parameters (all Responses-API mechanisms;
  we drive a web tab and send no request body).
- **The ~25-minute sizing is unchanged, and now says where it comes from.** OpenAI publishes no
  per-turn figure for either model; the one official latency number (OSWorld 2.0, ~40 min/task for
  Astra against ~75 for Sol) measures multi-step agentic tasks and is the wrong quantity for sizing a
  chat timeout. This store's own 63 completed rounds are the real evidence: p50 1993s, p90 4802s.
  Prose that cited "a GPT-5.6 Pro round" as the justification now cites that instead.

Note for anyone reading the 2026-07 entry below: its claim that model selection "targets the switcher
*label*, so it survived the 5.5→5.6 swap untouched" was falsified by the GPT-6 build documented above.
Addressing by label survived a model swap; it did not survive the picker being redesigned.


### Changed — work that makes no progress now costs nothing and says nothing

A first-principles efficiency pass, driven by counting what the running system actually did rather
than by guessing where time goes. Three of the four findings were pure waste hiding in plain sight in
the daemon log and the event table.

- **A requeued round no longer hot-spins the daemon.** `ready -> queued` was 93% of all state events
  in the live store — 2461 of them from a single round, one every ~2.2s for 91 minutes, ending only
  because a human cancelled it. `_gate` requeues a round when the egress gate fails *transiently*
  (`gh` missing, timed out, API error) and its docstring claimed "the daemon poll paces the retry";
  nothing paced it, because a requeued round was instantly re-claimable and each cycle shelled out to
  `gh` again. Rounds now carry a `not_before` fence that `claim_ready` honours, with exponential
  backoff (5s doubling to a 180s cap) and a bound: past five retries this is a standing `gh` problem,
  not a blip, so the round blocks for a human — carrying the same `not_sent_proven` stamp the
  send-phase precheck uses, since the gate runs strictly before `begin_send`. Schema 4.
- **Idle maintenance stopped probing a browser that was not there.** `tab sweep skipped: URLError`
  was the single most common line in the daemon log — **6896** of them, one per minute for about five
  days, while Chrome simply was not running. Maintenance is now skipped entirely when nothing has been
  dispatched that could leave a tab behind, the probe backs off when it fails (to a 600s cap) and
  resumes its normal cadence the moment the browser answers, and only the *transitions* are logged.
- **Consecutive identical log lines collapse.** The same `tab sweep HELD` line appeared 325 times for
  one unreconciled round whose state never changed once. Repeats now print once and report
  `(repeated N×)` when the line finally changes. A small wrapper around the daemon's own stderr —
  worker output is untouched.
- **Two operator steps that should not have existed.** `enqueue --kind retrieve --parent <rid>`
  refused without an explicit `--conversation` even though the store already knows the parent's
  conversation; it now resolves it (an explicit value still overrides, and a parent with no recorded
  conversation still refuses, naming `find-conversation`). And re-firing a proven-unsent round meant
  hand-writing Python against the live store to rewrite the prompt's rid sentinels and re-assemble the
  spec — done twice by hand during this release. `cgc_spool.py refire --rid <rid>` does it, and
  refuses anything not durably proven unsent by reusing `_release_eligible` rather than inventing a
  second definition of "safe to send again".

### Fixed — the picker actually works on the tab the daemon opens

The slider fix above was verified by attaching to an already-open, settled tab. The daemon opens a
FRESH tab per consult, and there it failed every time — a real consult burned its three retries and
blocked with `model_not_selectable` while the tier button sat right there. Two independent bugs, both
invisible to the test suite because both fixtures encoded the same wrong assumptions the code did.

- **Candidates were addressed by index into a live NodeList.** `_CAND_JS` is re-evaluated inside every
  call, so reading labels and then opening `c[i]` are two round-trips with a React re-render in
  between. Live: labels read `['Extra High']`, then opening index 0 opened the Chat/Agent MODE TOGGLE
  — whose menu has no slider and no tier items — and since the count read back as 1, the tier switcher
  was never tried at all. Hence the honest-but-useless `switcher shows 'Chat'`. Candidates are now
  addressed by identity: one evaluation finds the button by label AND clicks it, returning the label
  it actually opened, and an open that does not match what was asked for is discarded rather than
  acted on. The composer-scoped switcher (`form button[aria-haspopup=menu]`, minus the plus button) is
  tried before the document-wide scan, which stays as the fallback for other builds.
- **The label parser rejected the real DOM.** `_slider_label` returned `""` for any line without a
  comma, but the picker group renders `"Pro, 5 of 5."` only once keyboard interaction is active — a
  fresh tab shows the bare word `"Pro"`. So the walk drove the slider correctly to the target and then
  compared every reading against `""`: never a match, run to the ceiling, report failure. Traced live,
  one press at a time: `now` went 4→3→2→1→0→…→4 with `first` tracking each tier, and `_slider_set`
  still returned `(False, '')`. Both forms now parse, and the state read carries a second source — the
  composer button's own label, the same text the verdict already trusts — so the walk is never blind.

Verified on a fresh daemon-style tab: `High → Pro` confirmed in 8.6s, where the same path failed
outright before.

### Fixed — a proven-unsent round no longer eats its request-key forever

Found by dogfooding the picker breakage above. `model_not_selectable` is a **pre-click** failure —
the driver refuses to submit and the state machine already treats that marker as proof nothing was
sent — but when the retry budget ran out, the round went terminal as `blocked` with
`send_disposition` left NULL. `_release_eligible` only ever considered `GATE_REJECTED`/`FAILED`, and
`_idempotent_receipt` did not treat `blocked` as terminal at all, so it fell through to the
live/completed branch. Re-firing the same consult with the same `--request-key` therefore returned
an **idempotent receipt pointing at a dead round** — no error, no retry, no way forward short of
inventing a new key. Two real consults sat in that trap; one for nine days.

- **The proof is stamped where it is proven.** Every send-phase fail-closed marker now writes
  `send_disposition=not_sent_proven` in the same transaction as the block — retry exhaustion
  (`_requeue_or_block`) and the immediate login/captcha/rate-limit class alike. Both are pre-click by
  construction: the login and captcha exits come from the composer probe that runs before anything is
  typed, and the only `rate_limit` detector outside it lives in the wait loop, whose
  `waiting -> blocked` path is a different, post-send transition that is deliberately left unstamped.
- **A stamped `blocked` round releases its key; an unstamped one still cannot.** The stamp, never the
  state name, is what proves no-send — so the post-send blocker keeps the key owned exactly as before.
  `_idempotent_receipt` now handles `blocked` in the terminal branch and refuses with a message naming
  the prior round and its state, instead of handing back a receipt for something dead.
- **`reconcile` is a command now.** `record_not_sent_proof` was documented as *the* operator act and
  had no CLI — reconciling a stuck round meant hand-writing Python against the live store, which is
  what this release's own recovery required. `cgc_spool.py reconcile --rid <rid> --not-sent
  --evidence "<what you checked>"` performs it; evidence is required and non-empty, `--not-sent` must
  be explicit, and a bad rid or an in-flight round exits with `CGC_ERROR`, not a traceback. It also
  stamps an already-`blocked` round in place, without a state change — otherwise the command could not
  repair the rounds this very bug created. `BLOCKED` remains structurally unreachable in `_LEGAL`.
- **`docs/TROUBLESHOOTING.md`** documents the whole recovery: `find-conversation` finds nothing → look
  in ChatGPT's own history → stamp it. With the honest caveat the tool already makes: a closed tab or
  a virtualized thread looks identical to a prompt that never landed, so look before stamping.
- **`CDP.call` honours a timeout longer than its socket's.** The deadline was enforced in a Python
  loop around `ws.recv()` while the socket kept its 10s connect-time timeout, so any longer call died
  with `WebSocketTimeoutException` well before its own deadline (hit live driving a 40s evaluation).
  The socket timeout is now stretched for the call and restored in `finally`.

### Fixed — the tier picker follows ChatGPT's new power slider

ChatGPT replaced the composer's tier menu with a **power slider**, and the old picker could no
longer reach Pro. Probed live: the composer keeps one switcher button whose label is the current
tier, but its menu now holds `[role=menuitem][aria-label="Power"]` wrapping a `[role=slider]`
(`aria-valuenow` 0–4, ArrowLeft/ArrowRight, saturating at both ends) that maps onto
`Instant / Medium / High / Extra High / Pro`. There is **no `Pro` menuitem in that menu at all**, so
the click-the-item path could only ever "succeed" on a tab already sitting on Pro — every other tab
failed closed and refused to send.

- **Slider is the primary path.** `_slider_set` saturates left to a known position, then steps right
  one tier at a time, re-reading `(label, valuenow)` after every press and stopping the instant the
  target matches. Labels are read from the live DOM (`"Pro, 5 of 5."` → `Pro`), never hardcoded, so
  a tier rename does not need a code change. Verified live: Instant→Pro 6.6s, Medium→Pro 5.8s,
  Pro→High 5.2s, already-on-target 0.0s (the verdict short-circuits without touching the UI).
- **Fail-closed is side-effect-free again.** A target this account does not have used to leave the
  slider wherever the rightward search gave up — the composer silently ended up on the HIGHEST tier
  it passed through while the error still claimed the tier "could not be changed", and
  `--allow-model-mismatch` would then have sent on the most expensive tier the user never chose.
  Every failure return now walks back to the entry position (bounded, best-effort, never looping on
  a restore press that does not land). Verified live: High + unreachable target → refused, left on
  High.
- **The refusal names the tier, not the mode toggle.** `_model_verdict`'s no-match fallback reports
  `labels[0]`, which on a project page is the Chat/Agent toggle — the error told users the switcher
  showed `Chat` when the question was about a reasoning tier. The slider-observed label now wins
  that fallback.
- **Two fallbacks kept, deliberately.** The flat-menu click (older builds) and a submenu sweep (this
  build duplicates the tiers under `Advanced → Effort`) still run when the slider path does not
  land. ChatGPT ships this UI in stages; a single-mechanism picker is what just broke.
- **Keys-not-landing no longer false-bails.** A press is confirmed by a short bounded poll (≤3 reads
  at ~0.2s) instead of one flat 0.3s sleep — live settle time is 0.35–0.45s, so the old read
  mistook a merely-slow frame for a dead control.

### Fixed — a completed round's answer reaches its address without a waiter

Field incident: a detached `await` was stopped by the caller's harness (twice). The round finished
normally — `completed_verified`, 23KB of answer durably committed — but **nothing was ever written
to the path every receipt had printed**, because the answer file was materialized ONLY inside
`await`. A promise no writer was keeping: the caller fell back to `until [ -s <path> ]; do sleep 20;
done` and would have polled forever. A store scan found 33 of 39 completed rounds with nothing at
their recorded address.

- **The producer materializes.** `_wait_phase` now writes the answer to the round's recorded
  `out_path` immediately after `store.finish` commits it (`_publish_answer`) — so the artifact's
  existence no longer depends on a notifier being alive at the instant of completion. Written
  strictly AFTER the commit: a file that appeared first would let a watcher read an answer for a
  round that then failed to commit. Unverified salvages are materialized too — the verdict lives in
  the store and the envelope (`await` still returns 3), while the file is just the artifact, and a
  human cannot review what was never written. The recovery path's reconciled SOURCE round gets its
  answer written as well; its own waiter is gone by construction, which is the whole reason that
  path exists. The file remains a derived view: a failed write is logged and left for `await` to
  repair, never allowed to fail a round whose answer is already durably committed.
- **`status --rid` reports `answer_on_disk`.** An address can lie — `/tmp` is evicted, and until
  this release a round could complete with no writer. Printing the path without saying whether
  anything is AT it is what let a caller watch a file nobody was writing.
- **`SKILL.md`: a stopped `await` is a non-event, and a shell wait loop is not a substitute.** The
  round lives in the store and the daemon finishes it regardless; re-arm `await --rid <rid>`. An
  `until [ -s … ]` loop cannot terminate on `blocked`/`failed`/`possibly_accepted` — precisely the
  states that need a human — and reads an unverified salvage as success.

### Changed — the return of a command is an address, not a status bit

An exit code routes the caller; it does not tell them where anything is. Applied across the
caller-facing surface: wherever the system already knew an identifier or a path, it now mints and
returns it instead of demanding the caller invent one and hand it back.

- **`await --out` is an override, not an argument.** The answer's address is chosen ONCE, when the
  round is created (`--out`, or the default), and recorded on the round; `await --rid <rid>` reads
  it back, materializes there, and returns it as `answer_path`. It was `required=True`, so the
  caller had to carry a path from `fire`'s JSON receipt into a second command — the exact
  copy-a-path-between-blobs step `fire` exists to delete, and the last one standing. It was also a
  live hazard: a divergent `--out` wrote the answer to an address nobody recorded, leaving the
  store naming one location and the disk holding another. An explicit `--out` still writes a
  second copy for a human and deliberately does *not* rewrite the round, so `status`, the
  raw-salvage lookup, and every other reader keep trusting one address. Legacy rows with no
  recorded path fall back to the same default `enqueue` would have chosen. Every printed `await`
  command (fire's receipt, `_post_create_receipt`, the daemon-down `next_command`) drops `--out`.
- **A `retrieve` mints its own rid.** `enqueue --kind retrieve` has no prompt to read a
  `BEGIN_RESPONSE:` sentinel from, so `--rid` was required and hand-written — the last remaining
  path to `bad_rid`, and it burned a live recovery in the field. A retrieve's own rid is pure
  bookkeeping (what identifies the recovery is `--parent`, the round being recovered), so there was
  never anything for a caller to know. It is minted and returned in the receipt; a rid that *is*
  passed still has to be canonical. Every printed retrieve command drops `--rid <new-rid>`.
- **One definition of the rid shape.** `cgc_spool.new_rid()` lives next to the `_RID_RE` that
  validates it; `consult.cmd_prep` no longer spells the format out a second time, where a drift
  would have been unobservable until rounds started refusing to enqueue.
- **`status --rid` names the artifacts.** It reported a state word and an attempt id; it now also
  reports `out_path` and `conversation` — where the answer is, and which thread holds it, the
  latter being exactly what a stranded round's recovery is addressed by.

Field incident: a submit clicked, the DOM rid echo was unreadable, and the round went
`possibly_accepted` with **no conversation recorded**. Recovery is addressed *by conversation*, so
there was nothing to retrieve from — while the answer was generating in a tab the daemon was about
to sweep. A human had to copy 32KB out of the browser by hand. The send fence was never in
question; what failed is everything downstream of it.

### Fixed
- **An unconfirmed send keeps its address.** `submit` now resolves the tab's `/c/<id>` on *every*
  post-click outcome (`unknown_send`, `selector_drift`, ok) and reports it in the envelope; the
  worker records it via the new `Store.link_conversation` — state untouched, so an unconfirmed send
  is never laundered into a confirmed one — which puts the round in `recover()`'s `retrievable`
  bucket and lets the existing read-only auto-retrieve resolve it. Linked only on the uncertain
  branch: a re-queued proven-not-sent round must not inherit a thread.
- **A landing can be read without the turn adapters.** `_send_proven_by_landing` upgrades
  `unknown_send` to a landed send when the tab entered a thread it did not hold *and* our rid is
  rendered in that thread (`_rid_in_main`, scoped to `<main>` with no body fallback — it runs
  precisely when ChatGPT's DOM has moved — so the sidebar's derived titles cannot match).
  Both facts are required: `location.pathname` moves on plain navigation into an existing
  thread, so the URL alone would let a no-op click plus any unrelated navigation read as a
  successful send — silencing the one failure that is meant to summon a human, and pinning the
  global active-thread to a conversation that is not ours. The waiter still verifies
  `END_RESPONSE:<rid>`, so nothing is taken on trust that the answer will not have to prove.
- **The tab sweep no longer destroys the evidence it was told to preserve — without becoming a
  permanent outage.** `unknown_send` leaves its tab open on purpose; the sweeper's lease proves only
  "no live worker", which is not the same as "unowned" — an uncertain round has no worker and still
  owns its tab. An uncertain round's tab is now spared *by conversation* where one is known (precise,
  costs one tab, blocks nothing); only the case with no conversation holds the whole sweep. Either
  way the claim expires after 6h — pinning an addressed tab forever leaks the same browser one round
  at a time. `possibly_accepted` has no automatic exit, so an unbounded hold would let a single
  unreconciled round stop every future sweep — and a browser carrying enough tabs cannot open
  new ones, which is the failure that ends every consult. Fails closed if the store is unreadable.
- **The recovery loop terminates.** A retrieve that matched `END_RESPONSE:<source>` proved both that
  the source's send landed and what it answered, so it now closes the source round
  (`Store.adopt_retrieved_answer`). Sentinel-verified answers only — an unwrapped salvage cannot
  prove which turn produced it — and only when the source's rid lease is free, since the daemon's
  own one-shot auto-retrieve can be mid-wait on the very round a human-enqueued retrieve recovered.
- **Submit's subprocess budget raised 240s → 300s.** The conversation-id poll now runs on the failure
  paths, where the id it captures is the only thing that makes the round recoverable; a kill there
  loses stdout, which is how the round this budget protects became unrecoverable in the first place.

- **`enqueue` is idempotent on an exact repeat.** The canonical invocation is `enqueue && await`, so
  refusing a same-rid/same-bytes repeat short-circuited the chain that actually delivers the answer:
  the command failed identically on every retry while the round sat COMPLETED in the store, its
  22KB answer never materialized. Same rid + same bytes is the same request — nothing new is queued,
  the receipt says `queued: false`, and the caller proceeds to await. A DIFFERENT prompt under the
  same rid still refuses, and that refusal now names the round's state and the one command that
  follows from it (read/await the answer, continue with `--followup --parent`, render a fresh rid,
  or retrieve an uncertain send) instead of a bare "already exists in the store".

- **A follow-up that provably did not send is re-queued, not left uncertain.** The follow-up branch
  never checked `_NOT_SENT_RETRY` (the submit branch always did), so a fail-closed pre-click refusal
  — `model_not_selectable` when the thread's tier had dropped off Pro — was filed as UNCERTAIN. That
  is the costliest possible misfiling: it blocks the free automatic retry, burns a full auto-retrieve
  and then a manual retrieve hunting an answer that was never asked for, and leaves a human with only
  a resend left to try, under exactly the uncertainty the invariant exists to prevent. Observed in
  the field; it cost an hour and ended in a resend.
- **A failed wait no longer overwrites WHY a round became uncertain.** The uncertain fallback is also
  where the one-shot auto-retrieve of an already-uncertain round lands, and it stamped "accepted but
  wait produced no answer" — asserting a confirmation that never happened and erasing the real
  disposition (a proven-not-sent `model_not_selectable`) that a human needs to judge whether a resend
  would duplicate anything. The original disposition is now carried forward.

- **The proven-not-sent retry is bounded.** "Transient" means a retry MAY fix it, not that it will.
  Three begun sends that all died before the click is a standing condition — the observed one was a
  thread whose model tier had dropped off Pro, which no retry restores — and each turn of an
  unbounded retry opens a browser tab, exhausting the one resource whose exhaustion ends every
  consult. After three the round BLOCKS: terminal, never sent, addressed to the human who can fix it.
- **`await` reports an uncertain round as 3 (a human must act), not 1 (broken).** That is the
  documented contract, and nothing about an uncertain send is broken — it may well have landed.
  Reporting it as broken made every one of these read as a tool failure in the caller's log
  ("failed with exit code 1") instead of as the one action item it is.
- **`enqueue` reads the rid from the prompt.** The rid is a property of the RENDERED PROMPT — prep
  writes `BEGIN_RESPONSE:<rid>` into the text and the waiter accepts an answer only if that exact
  sentinel returns — so `--rid` is now optional, and one that DISAGREES with the prompt is refused
  rather than silently producing a round that could never be confirmed. Hand-typing the format was a
  step that only ever produced `bad_rid`.

### Fixed — the three deferred round-5 residuals (#1, #2, #3)
- **#2 The follow-up landing window keeps polling for the rid echo.** Count growth broke the loop
  immediately, leaving the authoritative rid read as a single shot against a turn whose text had not
  hydrated — a landed follow-up reported as `rid_echo_mismatch`, i.e. a false uncertain on a send
  that did happen. Count growth is now a hint; the canonical echo (or the deadline) ends the loop.
- **#3 One in-flight send per conversation.** A thread is one shared composer and one ordered
  transcript, so two overlapping sends into it are two writers on one mutable resource. The
  per-conversation mutator lease is released once the send LANDS, leaving the whole answer wait
  unguarded. A follow-up whose thread has a live round (`sending`/`accepted`/`waiting`) is now not
  CLAIMED at all — refusing at claim time spawns no worker and so cannot spin; the round stays
  queued until the thread frees. Scoped to follow-ups (a `retrieve` is read-only and IS the recovery
  path) and to genuinely live states (an unreconciled `possibly_accepted` would embargo its thread
  forever).
- **#1 The inherited-lease handoff is proven against the kernel, not asserted.** The prior tests
  covered the fd registry and the subprocess kwargs — the intent. The guarantee is an OFD property,
  so the new tests run the real schedule: a child inherits the rid/browser/conversation descriptors,
  the backend closes its own handles, contenders are verified BLOCKED, and ownership ends only when
  the child exits. Confirmed discriminating — the same flow without `pass_fds` leaves the lease free.

### Added
- `cdp_consult.py find-conversation --rid <rid>` — read-only search of open ChatGPT tabs for the rid
  that is inside the prompt we sent. It is the last automated step before a human reads the screen,
  and `await`'s uncertain-round message now names it. Best-effort by construction (a virtualized
  thread can scroll the turn out of the DOM); a miss is reported as a miss, never as "not sent".

### Docs — examples/ and SKILL-NOTES.md stopped teaching a send path `auto` mode denies

Every file under `examples/` taught `bin/cgc submit --rid … && timeout 899 bin/cgc wait … --timeout
870` — a direct send from the agent's own Bash call, which docs/ARCHITECTURE.md documents as hard-
denied by Claude Code's auto-mode classifier, plus a `submit`/`wait` verb pair `bin/cgc` itself has
retired. `review-a-pr.md`'s "one-time setup" also told the reader to run `doctor --deep` before every
walkthrough, directly against SKILL.md's "never preflight" rule. All seven examples and the two
`examples/_specs/*.md` contracts are rewritten around the current `fire` → `await` path, verified
against `consult.py --help`/`cgc_spool.py --help` rather than copied from memory. `fire` folds
`deliver`+`prep`+`enqueue` into one call, so the old `REFS_FILE=$(bin/cgc deliver … | python3 -c
'...')` shell dance, the manual `--out ./cgc_answers/…`, and the `timeout N` wrapper all disappear —
each example is shorter than before, not just corrected. `plan-a-feature.md`'s `--output-file` was
missing the `--output-replace` its own `plan-output.md` spec needs (it defines a full findings shape
of its own); added, closing one live instance of the two-competing-findings-formats bug consult.py's
`REPLACE_OUTPUT_CLOSE` already warns against. `hard-reasoning.md`'s no-repo example dropped an
unnecessary `gh gist create` step in favor of `--no-code` with the problem inline, which is what that
flag is for.

Every example that showed a follow-up round instead earns it: architecture-decision.md's spike result
can flip the recommendation, debug-second-opinion.md's probe result can confirm or kill the top
hypothesis, plan-a-feature.md's migration constraint invalidates part of the plan, review-a-pr.md
sends round 2 only for a finding still open after checking it locally — never "verify, then follow up"
as a default ending, since a follow-up spends one of the account's few weekly Pro messages.

`SKILL-NOTES.md` still walked `prep → deliver → submit → monitor → retrieve → use → follow up` as a
single agent-visible pipeline with no daemon, no store, and six of the ten `skill/scripts/*.py` files
missing from its own "Files" table — accurate before the daemon/store refactor, silent about it since.
Rewritten around the same fire/enqueue/daemon/await path docs/ARCHITECTURE.md documents, with one
correction ARCHITECTURE.md doesn't carry: its file-delivery section claimed gist upload was "fully
automatic given the allow rule," but `SKILL.md`'s current `allowed-tools` carries no `gh gist create`/
`gh api gists` rule, and the egress gate refuses any gist link by default (`CGC_GATE_ALLOW_GIST=1` is
opt-in) — gist delivery is human-initiated now.

## [0.2.1] — 2026-07-24

Driven by a first-principles maturity audit (a 25-min GPT-5.6 Pro deep review of a48e3d1 collided
with in-session user-side measurement). The audit's verdict: a strong anti-duplicate core inside an
internally contradictory product shell — so this cycle is shell work: one authority, one durable
home, one machine-readable contract, honest risk posture.

### Changed — BREAKING
- **The file-spool control plane is retired.** The SQLite store is the sole round authority;
  `CGC_STORE_BACKEND` is gone (no rollback to the spool), and the spool dir now holds only
  per-round logs (coordination state — heartbeat, singleton lock, leases — lives in
  `$CGC_DATA_DIR/locks`, see below). Legacy `pending/processing/done` lifecycle, per-rid status
  files, pid fencing, and `lifecycle_lock` are deleted (~700 lines).
- **The store moved out of /tmp.** `control.db` lives in `CGC_DATA_DIR` (default
  `~/.local/state/cgc`) — durable state was living in a directory docs called deletable, making
  `synchronous=FULL` crash-consistency moot across reboots. A legacy `/tmp`-era DB is relocated
  automatically (sqlite backup API; original kept as `*.migrated`). install.sh restarts the launchd
  daemon on upgrade to prevent version split-brain (observed live during rollout: the in-memory old
  daemon recreated an empty /tmp DB while new CLI code used the durable one, stranding another
  session's consult for 30 min).

The pre-tag adversarial re-review (same GPT-5.6 Pro thread, at 356cf7d) returned BLOCK with four
S3 correctness holes on the core trust guarantees; all are fixed below.

### Fixed — re-review release blockers
- **Worker crash recovery at reap time.** A worker that died mid-`sending` used to leave the round
  `sending` until the awaiter's full timeout (the daemon only classified at its own restart). The
  daemon now classifies on reap: `sending` → `possibly_accepted` within one loop; ready/waiting
  stay on their existing re-dispatch/reattach paths.
- **Cross-generation worker & browser fencing (flock leases).** The daemon's in-memory children
  map is only THIS generation's knowledge; a worker surviving its parent was invisible to a
  replacement daemon, which could sweep its tab, restart its Chrome, spawn a duplicate waiter, or
  promote its live `sending` row. Workers now hold a per-RID exclusive lease + a shared browser
  lease for their process lifetime (OS-released on any death); tab sweep / Chrome restart require
  the exclusive browser lease; startup promotion and re-dispatch touch only lease-free rounds.
- **Relocation is an atomic, fenced cutover.** The one-time /tmp→durable move now copies to a
  uniquely-named temp, validates (`PRAGMA integrity_check` + schema), fsyncs, then atomically
  publishes via rename — target existence now implies a complete DB; an interrupted fence
  (both files present) is finished on the next open; an old empty stub no longer suppresses
  relocation forever. The runtime writer fence: every store carries a `store_uuid`, the daemon
  heartbeat publishes its identity (protocol, schema_version, db_path, store_uuid, instance), and
  enqueue REFUSES (`store_mismatch`) when a live daemon is serving a different store or running
  identity-less old code. install.sh now FAILS an upgrade whose daemon restart fails (was a
  warning) — `--force` overrides.
- **Request-key fingerprint covers the logical request.** The idempotency identity is now a
  canonical fingerprint over kind + rid-independent prompt identity + project + model + `--parent`
  + explicit `--conversation`: the same key with different routing now CONFLICTS instead of
  silently returning the old receipt (an answer for the wrong causal request). The prompt identity
  comes from a `<RID>`-placeholder render (`prep` → `--logical-sha`), so a rid quoted in user text
  is never normalized away. Concurrent same-key enqueues resolve deterministically through the
  unique index (the loser returns the winner's receipt, never a raw constraint error).
- **Envelope contract hardened.** `await` now emits its one-JSON-line envelope on EVERY exit,
  including a store that cannot open (SchemaTooNew, corruption) and answer-materialization
  failures; `retryable:true` structurally always carries `next_command` or `human_action`.
- **Bare-auto follow-up edges.** The ambiguity refusal now counts queued/ready consults as
  in-flight, and compares the two most recently active DISTINCT threads (a busy thread can no
  longer hide a near-simultaneous completion on another).
- **Release hygiene.** `.omc/` local tool state untracked + ignored; the CI identity scan covers
  every tracked file (was .py/.sh/.md only); install.sh installs the same pinned
  `websocket-client>=1.6,<2` range CI tests and verifies the installed version.

Dogfooding this release's own re-review then exposed two recovery-path defects in the field
(the fix-verification consult hit a post-click WebSocket timeout and exercised the whole
uncertain-round machinery live):

- **`--kind retrieve` could never succeed.** Its waiter pinned the retrieve round's own (fresh)
  rid, which by construction never matches the conversation's actual last request —
  `rid_mismatch`, exit 2, unconditionally. The advertised recovery flow was broken. Retrieve now
  requires and pins the SOURCE rid of the round being recovered (`--parent`): the waiter locates
  that exact user turn (not merely the last one) and completes only from a sentinel-verified
  answer for it; if the thread has advanced past causal attribution it fails
  `rid_superseded`/`rid_absent` rather than silently committing a later same-thread answer. The
  envelope reports `source_rid` and the observed remote rid.
- **The waiter's rid-resolution grace was shorter than a real render lag.** A follow-up on a long
  thread took >2 min before the just-sent user message committed to the DOM; the 120s resolution
  window expired exactly there and burned the round's ONE-SHOT auto-retrieve on a render lag.
  Grace raised to 600s — waiting longer on a wrong tab is free (read-only); giving up early costs
  the recovery.
- **A provably-unsent terminal failure releases its request-key.** The envelope's retry contract
  says "re-run the SAME fire, same `--request-key`" — but a prior round that terminally failed
  pre-send (cancelled, no-thread, gate-rejected; nothing ever left the machine) would answer that
  retry with its own dead receipt, permanently swallowing the request (observed live). Release is
  gated on durable no-send proof — GATE_REJECTED, a FAILED round with no send attempt on record,
  or an explicit operator `not_sent_proven` reconcile (v3 `send_disposition` column) — because
  generic FAILED is NOT proof: `possibly_accepted → failed` is a legal operator reconcile of a
  round that may have been sent. Fingerprints are compared before any release (a different logical
  request always conflicts), the key transfers to the successor in one transaction (no window
  where it is free), and the successor inherits the prior's resolved conversation/parent so
  same-fingerprint retries cannot diverge to different threads.

- **Sends survive a heavy, freshly-rehydrated DOM; pre-click failures are provably unsent.** A
  follow-up to a long thread died pasting the whole prompt in one `Runtime.evaluate` (the CDP reply
  outran the websocket read timeout on a ~30KB conversation DOM), leaving the draft in the composer,
  no click issued — and the round classified `possibly_accepted`, forcing a manual reconcile
  (observed twice). The composer is now cleared first, the prompt pasted in ~2KB chunks, and the
  pasted length verified before any click; any failure before the click exits
  `EXIT_NOT_SENT_PRECLICK` and lands as `FAILED` + `send_disposition=not_sent_proven` in one
  transaction — the same fire (same `--request-key`) retries safely with no operator step. Failures
  after the click keep the uncertain classification (the at-most-once invariant is untouched).

A second adversarial re-review (same thread, at 39eeb72) confirmed the architecture but found four
remaining concurrency/causality holes on the trust boundary; all fixed:

- **Ownership decisions happen only under the owned lease.** The reaper and a new periodic
  ownerless-`sending` sweep (startup and every poll share one path) reclassify a round only while
  HOLDING its exclusive rid lease; a worker that loses a lease race exits with a distinct code
  (`EXIT_LEASE_REFUSED`) and is inert at reap, so a losing duplicate can no longer get a live
  winner's `sending` round misclassified to `possibly_accepted`. Workers require BOTH leases: if
  the shared browser lease is unavailable (exclusive maintenance), the worker releases its rid
  lease and exits without touching the round.
- **Legacy DB relocation is serialized across processes.** The whole decision — stale-temp sweep,
  inspection, copy, publish, legacy fence — runs under one exclusive flock in the destination dir,
  closing the two-opener race where the loser's published copy was silently abandoned mid-write
  with the same store_uuid (undetectable by the identity fence). A pre-existing nonzero target
  must pass the same validation as a fresh copy (integrity + meta + store_uuid) before it may
  supersede the legacy DB; a partial/corrupt target is quarantined `.corrupt-*` and the copy redone.
- **Coordination locks moved to the durable data dir** (`$CGC_DATA_DIR/locks`, beside
  `control.db`): daemon singleton, browser lock, per-rid leases, and the heartbeat no longer live
  in deletable scratch where an unlink-while-held would split the fencing namespace; `CGC_SPOOL_DIR`
  now holds only logs. Without `fcntl` the fences fail CLOSED (startup error) instead of silently
  granting fake leases.
- **Low-level `enqueue --request-key` requires `--logical-sha`.** The substring fallback that
  replaced the rid inside the finished prompt could erase a literal occurrence supplied by a
  low-level caller and mint a false fingerprint match; refused instead.

A third re-review (at 5537dba) passed every prior gate and narrowed the remaining risk to two
browser-level schedules; both fixed:

- **Per-conversation exclusive mutator lease.** Two same-thread follow-ups (legal via explicit
  `--parent`) could interleave on the one composer: W1's click could submit W2's freshly-pasted
  bytes while W2's verification saw an emptied composer and exited "provably unsent" — a FALSE
  `not_sent_proven` that would authorize a duplicate send on retry. A follow-up now holds an
  exclusive per-conversation flock (same durable locks dir) across the whole mutating region
  (attach→clear→paste→verify→click→landing check); a second same-thread worker exits
  `EXIT_LEASE_REFUSED` untouched and is redispatched. Fresh submits (new thread) and read-only
  waits/retrieves take no lease.
- **Canonical per-turn rid parsing + interval-scoped answers.** A turn's rid was read by substring
  search, so a later prompt QUOTING `BEGIN_RESPONSE:<old-rid>` (ordinary audit content) could
  steal the old turn's identity and let a source-pinned retrieve persist the newer turn's answer.
  A turn's canonical rid is now the LAST complete bare-line BEGIN/END pair (the template's own
  footer always follows caller text, so a quote can never win); source-pinned waits take answers
  only from the DOM interval between the source turn and the next user turn, and fail
  `rid_absent`/`rid_superseded` when the interval can't be resolved — never a global fallback.

A fourth re-review (at 9bbc738) passed both round-three fixes and every earlier gate, and bounded
the remaining risk to two mechanical at-most-once holes; both fixed, plus two more field defects
the release's own consult traffic exposed:

- **Lease fds ride into the browser mutator.** The backend held the rid/browser/conversation
  flocks, but the CDP subprocess doing the actual clear/paste/click inherited none of them — a
  backend death mid-click released every fence while the orphan child could still submit another
  worker's bytes. Mutating CDP subprocesses now inherit the live lease fds (`pass_fds`); flock
  binds to the open file description, so ownership survives until BOTH processes exit. The Chrome
  relauncher deliberately does NOT inherit them (a restarted browser would pin the exclusive lease
  forever).
- **Conversation lock keys are canonical, fail-closed.** `--conversation <rid>` and
  `--parent <rid>` could reach the same thread under DIFFERENT lock files (raw string vs resolved
  id), defeating the mutator lease. An explicit `--conversation` must now be a bare canonical
  conversation id (rejected otherwise, with `--parent` named as the rid-targeting path); the
  worker revalidates before locking and fails a non-canonical row pre-send.
- **Turn text is read with line structure.** The composer pastes a prompt as one `<p>` per line;
  raw `textContent` concatenates them with NO newlines, so the line-anchored canonical parser
  could not see any rid in a live turn — a LANDED send was classified `possibly_accepted` because
  its own echo was unparseable. All user-turn reads now use the block-aware text walk (`__cgcText`,
  already used for answers) rather than raw textContent.
- **Landed-detection works on virtualized threads.** A long thread renders only the newest turns,
  so "user-turn count increased" can stay false forever after a real send; the count is now only a
  fast path, and the authoritative landed signal is the last rendered turn echoing OUR rid
  (canonical parse, 30s window) — with the wait phase's 600s grace still behind it.

### Added
- **JSON outcome envelope (schema 1).** Every `await` exit prints one machine-readable stdout line:
  rid, parent_rid, state, retryable, human_action, next_command, answer_path, log_path, confidence,
  error. Agents act on fields, not prose.
- **`fire --request-key`** — logical idempotency: same key + same content returns the original
  receipt (safe retry after lost output); different content refuses. Comparator normalizes the rid
  out of the rendered bytes.
- **`cgc cancel --rid`** — pre-send only (queued/ready), CAS-guarded, idempotent.
- **Strict follow-up resolution.** Bare `--followup` refuses when "the last thread" is ambiguous
  (a consult in flight, or two threads completed within 30 min); `--parent <rid>` is the
  agent-documented causal path and is recorded on the round.
- **Dead-reference detection at the gate.** Cited PR numbers and tree/blob/commit refs must exist
  (gh, deduped, capped): a typo'd `--pr` now fails in seconds at the gate instead of 25 minutes
  later at ChatGPT — the cost of offline `deliver`, repaid where gh already runs.
- **Ordered schema migrations (v2).** Version read before DDL, pre-migration backup
  (`control.db.v<n>.bak`), one transaction per version, and forward-refusal (`SchemaTooNew`) when
  the DB was written by newer code.
- **`cgc stats`** — completed/failed counts, unverified-completion rate, created→terminal latency
  p50/p90, and a sentinel-drift alarm (>25% unverified, n≥8). Baseline at introduction: 24
  completed, 20.8% unverified.
- **Store-aware browser maintenance.** Tab sweep and Chrome repair run only with an empty worker
  map; a browser permanently unable to open tabs no longer requeues attach-failures forever — the
  daemon escalates to a cooldown-bounded restart.

### Fixed
- `await` on the store path had no daemon-liveness check: a dead daemon meant 90 silent minutes
  instead of the promised one-line `cgc install-daemon` exit. Checked in every non-terminal state.
- `uninstall.sh` targeted the wrong skill directory (`open-claude-gpt` vs the installed
  `chatgpt-consult`) — default uninstall removed nothing.
- README's first-consult walkthrough taught the retired `cgc submit`; now fire → await.
- `make test` ran only the smoke test while `make check` claimed CI parity; it now runs the full
  suite. CI gains a real matrix (ubuntu 3.8/3.11/3.13 + macos 3.13 — the primary platform was never
  CI-run), a pinned `websocket-client>=1.6,<2`, and a doctor step that fails on crash/empty output.
- `fire`'s stdout carried two JSON receipts (enqueue's + fire's), breaking `json.loads` consumers.

### Docs
- **SKILL.md 51KB → 8.5KB** (~12.7k → ~2.1k tokens per activation, measured): activation
  discriminant with negative examples, the two-command path, the outcome envelope, a repeat-safety
  table, `--parent` follow-up, steering levers. History and catalogs moved behind references;
  retired-verb recipes deleted.
- **Honest risk posture:** README "Know the risks before installing" + SECURITY.md sections on
  ToS/account risk (programmatic output extraction sits against OpenAI consumer terms; the account
  risk is the user's), the local threat boundary (loopback is not process authentication), the
  exact gate guarantee (secrets/repos/refs — not arbitrary prose), and local retention/purge.

## [0.2.0] — 2026-07-22

The control plane is rebuilt on a single SQLite transactional store, replacing the file-spool / PID /
rename / lock / active.json arrangement. The cutover was driven first-principles from a design
teardown (`docs/plans/2026-07-21-reinternal-control-plane.md`) and then hardened against two
adversarial GPT-5.6 Pro code reviews (the second reached via the new causal follow-up, dogfooded).

### Added
- **SQLite transactional control plane (`cgc_store.py`)** — one authority for threads, rounds,
  attempts, and browser state (WAL, `synchronous=FULL`, `foreign_keys=ON`, 0600), with an explicit
  round **state machine** whose legal-transition table raises on an illegal move. Every recovery
  decision is a transition over NAMED states in one transaction, not inference over files and PIDs.
- **The at-most-once anti-duplicate invariant, made structural** — `sending`/`possibly_accepted` are
  never dispatchable; `begin_send` durably commits `ready→sending` before the click, so a crash
  mid-send becomes `possibly_accepted` and is never auto-resent. Exactly-once is impossible (no remote
  idempotency key); at-most-once automatic retry under uncertainty is the guarantee.
- **Store-native recovery** — startup promotion of interrupted `sending`, reattach of orphaned
  `accepted`/`waiting` rounds, ready-orphan re-dispatch, and a **one-shot read-only auto-retrieve** of
  a `possibly_accepted` round with a known conversation (the rid-sentinel completes it only if THIS
  round's answer is on the thread — recovers a stranded consult without ever risking a duplicate).
- **Zero-bookkeeping, causal follow-up** — `fire --followup` continues a thread with no id to track;
  `--parent <rid>` pins the follow-up to THAT consult's conversation (causal, unambiguous under
  concurrency). Fail-closed: a follow-up that resolves to no thread is refused, never opened fresh.
- **One-shot spool→store migration (`cgc_migrate.py`)** (drain-only: refuses active legacy work) and
  a `status` observability surface (round counts by state; `possibly_accepted` flagged NEEDS RECONCILE).
- **`consult.py fire` — deliver + prep + enqueue in one call.** The agent makes no decision between
  those three stages: deliver's `refs_file` feeds prep, prep's rid and prompt file feed enqueue.
  Splitting them across three Bash calls made the model copy implementation paths from one JSON blob
  to the next — pure token cost, plus a chance to relay the wrong rid — so a consult now costs two
  agent round-trips instead of four. The individual verbs remain for debugging and for editing the
  refs or the prompt in between. `deliver` and `prep` return their state (main prints it) so the
  fusion composes tested functions in-process rather than re-implementing them.

### Changed
- **One deadline replaces three timeouts, and two of the three were never timeouts.**
  `CONSULT_TIMEOUT_S = 1500` was an *expectation* — how long a GPT-5.6 Pro round reasons.
  `AGENT_POLL_S = 870` was an *observation interval*, sized to a believed 900s cap on background
  tasks the agent launches. Neither answers the question a deadline answers: past what point is
  waiting no longer explained by the work? That is one number, `STUCK_AFTER_S = 3600`, and reaching
  it means something is broken, so the response is to read the job log rather than wait again. The
  `timeout 899` wrapper, the 870/899 pairing, and the four-layer nesting (wrapper → agent window →
  daemon budget → child budget) are all gone.
- **The 900s background-task cap does not exist — measured, not assumed.** It was asserted in a
  dozen places in this repo with no evidence, and the entire slicing apparatus existed to satisfy
  it. An unbounded background waiter is accepted, and an unbounded 1000-second task ran to
  completion (`SURVIVED_1000s`, start/end markers 1000s apart). The wrapper only ever truncated
  healthy consults.
- **Waiter exit codes collapse from five to three**, because three things are actionable: `0` the
  answer is on disk and its path is printed, `3` a human must act in the ChatGPT window, `1` broken
  and the job-log path is printed. Exit `5` "still running" is gone — a consult routinely outlasts
  any particular observation, and making that an exit code turned every healthy 25-minute round
  into a failure the caller had to notice and manually retry. Waiting longer is the waiter's job.
  Exit `4` "no usable answer" and exit `2` "error" merge: they differ in cause but not in what the
  caller does next. `cdp_consult.py wait` keeps the finer set internally so the *cause* still
  reaches the log — cause is worth keeping where it aids diagnosis, not where it forces the caller
  to branch on a difference it cannot act on.
- **Success hands back a path, not a lecture.** `enqueue` and `await` printed multi-line guidance
  blocks on every invocation; they now print the one command or file that matters.

### Added
- **`enqueue --kind retrieve`** — attach to an EXISTING conversation and read its answer. A
  consult's ChatGPT conversation outlives its waiter whenever the daemon restarts, crashes, or the
  user closes Chrome, and the spool had no operation for that: `submit` opens a new conversation
  and `followup` sends another message. The only recovery left was a direct agent-side wait — the
  path auto mode blocks by design. The recovery path must not be the forbidden path. retrieve sends
  nothing, so there is no payload for the gate to validate; that is enforced structurally rather
  than trusted, since the job carries no prompt and the daemon refuses one that does.

### Fixed
- **Answer detection had gone blind against ChatGPT's current DOM — every consult on that build ran
  its full 25-minute budget and returned nothing.** All four parsers selected assistant turns with
  `[data-message-author-role="assistant"]`; the live build marks the turn `data-turn="assistant"`
  and leaves `data-message-author-role` on the *user* node only, so `querySelectorAll` returned
  **zero** assistant nodes, the sentinel could never be found, and `wait` timed out reporting
  `ac=0`. Confirmed live against a running conversation: old selector `ac=0`, new selector `ac=1`
  with `len=926` on the same streaming answer. All four implementations now match either shape, and
  the selector is named ONCE (`_SEL_A`/`_SEL_U`/`_SEL_ANY` in `cdp_consult.py`) instead of being
  retyped in six JS string literals where the next rename would again have to be found six times.
- **`submit` reported a model it was not running on.** It printed `{"model": "Chat",
  "modelConfirmed": true}` for a `--model Pro` consult. Confirmation scans every switcher — which is
  right, since ChatGPT splits model and reasoning effort across two menus — but the *reported* model
  was always `labels[0]`, and `labels[0]` is the composer's **mode** toggle (Chat / Agent / …), not
  the model pill. So a correctly pinned Pro run recorded itself as running on "Chat": a record that
  contradicts itself in one JSON object, makes a healthy run look broken, and would disguise a
  genuinely wrong tier just as well. `_model_verdict` now reports the switcher that actually carries
  the tier. Verified live: the project page shows `['Chat', 'Pro']`, the conversation `['Pro']`.
  This guard had no test coverage at all; it now has six.
- **A daemon that died mid-consult left `await` looping forever.** The liveness check was gated on
  having seen the job picked up, so once a job reached `processing` the check switched off — every
  later `await` then waited out its whole window on a job nobody was working. Liveness is now
  checked in every state, and a daemon that stays gone past `DAEMON_GRACE_S` ends the wait as
  broken — the one case where "still running" would be a lie, since nothing can ever finish it.
- **Jobs stranded in `processing/` were lost silently.** Workers are children of the daemon and
  nothing ever re-scans `processing/`, so a crash or launchd restart orphaned the consult while
  `await` kept reporting it healthy. The daemon now rescans for them every 60s — requeuing only
  those older than a worker's hard ceiling (`STUCK_AFTER_S + 120`), so a still-live worker can
  never be double-sent and billed twice. (Scanning only at startup was not enough: a daemon that
  restarts early in a job's life scans while that job is still ineligible and never looks again.)
- **The launcher discarded Chrome's own error output** to `/dev/null`, so the one failure that
  actually kills a consult — the debug Chrome not coming up — was undiagnosable. Chrome's output now
  goes to `$CGC_STATE_DIR/chrome.log`, the failure path prints its tail and distinguishes "Chrome
  exited" from "Chrome is up but never opened the port" (a second Chrome holding the same profile).
  The readiness wait went from 10s to 40s: a warm profile exposes the port in ~2s, but this also
  runs from a launchd agent whose I/O is deprioritized, and a false negative costs a whole round.

### Changed
- **The daemon no longer swallows its workers' output.** `_run` captured stdout+stderr and discarded
  everything but a 240-char tail folded into the status message, so when a consult produced nothing
  the waiter's per-poll heartbeat (`CGC_WAIT alive: gen/len/done/begin/end/ac`) — the one line that
  says *which* failure happened — was gone. Each job now streams a full transcript to
  `$CGC_SPOOL_DIR/logs/<rid>.log`, **live**, so a 25-minute consult can be watched while it runs;
  `await` names that path on every failure. This is what turned today's two silent 25-minute
  failures into a diagnosis in seconds.
- **The egress gate distinguishes "could not check" from "not public".** They demand opposite
  actions and were reported identically: a `gh` that timed out produced "repo … is not confirmed
  PUBLIC", which reads as a security verdict the repo never earned and tells the caller to give up
  on a job a retry would have sent. `unverified:` now marks a failed *check* (retry) and `refused:`
  a real verdict (stop). `gh` reads its token from the OS keyring, which can block far longer under
  a launchd daemon than in a shell, so the gate also allows 25s and retries once — a single 20s
  attempt cost a real consult its whole budget. A 404 stays terminal: that IS gh's answer.
  The daemon no longer marks the plist `ProcessType: Background`, which told launchd to throttle a
  job whose entire purpose is driving a GUI Chrome. **Re-run `cgc install-daemon` to pick this up.**
- **`prep` stopped dumping MCP-only artifacts into the agent's context.** `poll_js`, `preflight_js`,
  the window script and the ScheduleWakeup wake plan exist only for the MCP fallback; nothing on the
  default CDP+daemon path reads them (`cdp_consult.py` rebuilds the sentinels from the rid). Printing
  them cost ~2.5k chars of dead JS on every consult. The CDP path now prints `request_id` +
  `prompt_file` (115 bytes) and a `CGC_NEXT` line with the exact `enqueue` command to copy; the MCP
  backend still prints the full set.
- **Store is the default control plane** (`CGC_STORE_BACKEND=1`); the file-spool path is retained
  only as a rollback net, gated out of the store path. `bin/cgc submit`/`followup` retired — the
  daemon's gated send is the sole automatic egress path.
- **`STUCK_AFTER_S` 3600 → 5400 (90 min).** A deep re-reasoning follow-up was observed to think
  ~62 min; at 3600 the waiter timed out minutes before the answer landed and stranded the round.
  Completion detection itself is prompt; the budget was simply shorter than the long-tail work.
- **The consult tab never steals foreground focus** (`Target.createTarget background:true`; no
  `Page.bringToFront`).

### Security
- **The egress gate is enforced by the click owner too.** `cdp_consult.py submit`/`followup` run the
  full gate (public-repo verification + secret scan) over the exact bytes, fail-closed, so a DIRECT
  invocation cannot bypass the daemon's validator. A recognized code URL that does not canonicalize to
  a verifiable owner/repo (percent-/double-encoded, non-repo) now fails closed — closing a URL
  classification fail-open where a percent-encoded owner skipped visibility verification.
- **Rollback can no longer auto-resend** — legacy orphan recovery marks a no-conversation orphan a
  blocker for human reconciliation instead of re-sending it.
- **Scope of the gate's guarantee, stated exactly:** no recognized secret leaves, and every cited
  repo is gh-confirmed public. It does NOT vet arbitrary prose — a `--no-code`/follow-up prompt is
  exempt from the public-link rule by design, so the caller is responsible for its content. A typed,
  control-plane-attested source manifest (the stronger boundary) is tracked, not shipped.

### Fixed
- **Cross-attempt marker leak that caused an automatic duplicate send** — `_run` now returns only the
  current invocation's stderr (was a whole-file tail of the append-only per-rid log); the legacy
  Chrome-repair branch matches that scoped stderr too.
- **Legacy maintenance ran under the store backend** (`_recover_orphans`, `_sweep_tabs`) — gated to
  spool mode only.
- **`completed_unverified` is no longer automatic success** — `await` returns review-required and
  materializes the answer for a human (an unwrapped salvage can carry another round's answer).
- **Post-send blocker guidance** no longer recommends a duplicate re-enqueue; **auto-retrieve claim**
  is now one atomic transaction; **terminal rounds are immutable**; a **stale `.raw` sidecar** no
  longer downgrades a verified answer; ready-forever liveness and transient-gate stranding closed.

### Deferred (documented, tracked in the plan — NOT in this release)
- Typed `source_mode`/provenance gate; unwrapped-salvage structural attribution binding; full worker
  process-group kill/reap on daemon restart; migration payload import; `blocked` pre-/post-send state
  split; physical deletion of the file-spool machinery (kept as the rollback net).

## [0.1.0] — 2026-07-01

First public release. Experimental pre-release (the CDP/browser-automation path is
functional and fenced, but early — expect rough edges).

### Added
- **`prep --no-code`** for consults with no code subject — a maths proof, a research or writing
  question, a self-contained analysis. These were previously impossible: `prep` refused without a
  `--refs-file` ("there is NO override") and the daemon's gate refused a prompt with no code link,
  so the only route was gisting the question, which the gate also refuses by default. The flag
  renders an explicit "references no code" declaration that both the model and the gate read. It is
  scoped to that one rule: secrets are still refused, and any repo such a prompt does cite must
  still be gh-confirmed public — the security guarantees are unchanged, only the quality rule
  (don't send a *code* consult as blind prose) now correctly does not apply to non-code questions.
- Claude Code skill and `cgc` CLI for sending public-GitHub-linked consults to a
  logged-in ChatGPT web session; dedicated Chrome profile launch, doctor checks,
  model selection, background waiting, follow-up threads, and public-source delivery.
- **Per-rid job registry** for concurrent consults (replaces the single-active
  `active.json`): jobs keyed by request id, atomic + `flock`-guarded writes, tolerant
  of stale/corrupt state, and the same ambiguity refusal when several threads are live.
- **Cross-implementation parity test + CI** pinning all four sentinel parsers
  (`_sentinel_parse`, `_sentinel_js`, `retrieval_window.js`, `poll_js`) against a
  shared fixture corpus, so the parsers can't silently drift (Node runs it in CI).

- **`cgc set-project <url>`** — persist which ChatGPT project consults open, in a tool-owned
  config file (`~/.config/cgc/config`), so any user customizes it without editing a shell rc or
  Claude's settings; a `CGC_PROJECT_URL` env var still overrides it (`cgc_config.py`).
- **Auto-mode-safe egress daemon** — `cgc watch` (foreground) and `cgc up` (Chrome + daemon,
  detached) run the actual send to ChatGPT out-of-band from the agent, so Claude Code's `auto`
  mode data-exfiltration classifier (which sits above the permission system and isn't
  suppressible via `permissions.allow`) never sees an agent Bash call touch `chatgpt.com`.
- **`cgc enqueue` / `cgc await` / `cgc queue`** — the agent-facing side of the daemon path: pure
  local file I/O (write a spool job, poll for the answer, or check daemon liveness + spool
  contents) with no network access, so it's unaffected by the classifier. Exit codes mirror
  `wait` (0 done, 3 blocker, 4 no-answer, 2 error/setup incl. daemon not running).
- **`validate_prompt` egress gate** (`skill/scripts/cgc_spool.py`) — before the daemon
  (`skill/scripts/cgc_daemon.py`) sends anything, it independently re-verifies every referenced
  GitHub repo is gh-confirmed public and scans the rendered prompt for secret shapes, failing
  closed on either check — a validating gate, not classifier evasion.
- `CGC_SPOOL_DIR` (default `$CGC_STATE_DIR/spool`) and `CGC_GATE_ALLOW_GIST` (default `0`,
  gist links refused by the gate unless set) configure the daemon path; `cgc doctor` now also
  checks the daemon is running.

### Hardened
- Public-source provenance is fail-closed by default.
- Remote debugging is loopback-bound and verified by the doctor; `cgc doctor --secure`
  now hard-fails when it can't verify the bind address (not just on a routable one).
- Answer retrieval uses a fenced, line-anchored BEGIN/END sentinel parser; all four
  implementations read the DOM via a block-newline `textContent` walk (not `innerText`,
  which collapses on a backgrounded tab).
- Follow-up commands pin the intended conversation and request id; conversation
  identity matches on the URL path only (a spoofed `?x=/c/<id>` query can't fool it).
- Waiter salvage writes an `<out>.raw` copy on both the timeout and stable paths;
  `submit --reuse-tab` requires the user-message count to actually grow; `_write_state`
  surfaces a `CGC_WARNING` instead of silently swallowing an unwritable state dir.
- `uninstall.sh --purge` guards the Chrome-profile directory the same way it guards
  the scratch dir (won't `rm -rf` a path that doesn't look like a dedicated cgc dir).

### Changed
- The installable skill is now named **`chatgpt-consult`** (installs to `~/.claude/skills/chatgpt-consult`). The project/repo remains `open-claude-gpt`.
- **`cgc install-daemon` / `uninstall-daemon` — the daemon is now permanent, so a consult never
  stalls waiting for a human.** Previously the egress daemon had to be started by hand (`cgc watch`),
  which meant an agent could prep and enqueue a consult only to discover nothing would send, then
  interrupt the user mid-task. `install-daemon` registers it as a launchd agent (`RunAtLoad` +
  `KeepAlive`): up at login, respawned if it dies, and it opens the debug Chrome itself. Run once,
  never again. The daemon still runs in the user's own session and is still never started by the
  agent — the security model is unchanged, only the number of times a human is needed (now: once).
  The generated plist bakes the installing shell's `PATH`, without which a LaunchAgent's minimal
  `PATH` would break the gate's `gh` repo-visibility check.
- **The agent no longer preflights the daemon.** SKILL.md/ACTIVATION.md now explicitly forbid running
  `cgc queue`/`doctor` "to make sure" before a consult: it spends tokens every round to learn
  something it wouldn't act on, and `enqueue`/`await` already fail in one actionable line (exit 2).
- **Timing defaults resized to 25 minutes throughout — that is simply how long a GPT-5.6 Pro round
  reasons.** The daemon's per-job budget (`cgc enqueue --timeout`), `cdp_consult.py wait`, and
  `followup --watch` all default to **1500s / 25 min**, and `prep --expect-minutes` defaults to **25**.
  The one number that is *not* 25 min is the agent's own `cgc await` window (**870s**): Claude Code's
  background-task guard blocks any bounded task capped over 900s, so the agent must watch in chunks —
  its *effective* wait is still the full 25 min, via exit 5 + re-await. That slice size is now the
  named `AGENT_POLL_S`, distinct from the single `CONSULT_TIMEOUT_S` every real timeout uses — one
  magic number no longer stands in for two unrelated things. The skill documents that a consult is a slow, proof-shaped,
  multi-angle round — so the question and the prompt must be precise, and it should only be spent on
  the hardest open-ended work.
- **New `cgc await` exit code `5` = still running** (was: conflated into `4`). `4` had meant both "the
  daemon finished and produced nothing" and "my local window elapsed while the consult is healthy" —
  opposite situations demanding opposite actions. At the old 870s-everywhere defaults the second case
  was rare; at a 25-minute budget it is the *normal* path, so every consult would have looked like a
  no-answer failure at 14.5 min. `5` now means "re-run the same await"; `4` keeps its true meaning.
- **Prompt guidance retargeted to the GPT-5.6 family** (`gpt-5.6`→sol / terra / luna, GA 2026-07-09; the `Pro Extended` ChatGPT tier now runs sol-class). `references/gpt-5.6-prompting-principles.md` replaces the 5.5 file, grounded in OpenAI's "Using GPT-5.6" guide (which states 5.5 prompting carries forward) and enriched with the 5.6 deltas that matter here: shorter-prompts-measurably-win, avoid blanket "be concise" (5.6 may truncate the artifact — use prioritization), the tier-is-the-mode / "prompt the task not the mode" rule, and safeguard behavior. Plus a retrieval-budget stopping rule, the persona-vs-personality split, and an explicit "no preamble — sentinel-wrapped answer only" note. The outcome-first `PROMPT_TEMPLATE` is unchanged; model selection targets the switcher *label*, so it survived the 5.5→5.6 swap untouched. SKILL.md now notes a GPT-5.6 safeguard refusal as a possible `blocker` and its mid-stream classifier pauses as a non-stall for the waiter.

### Fixed
- **Project-scoped conversations** (`/g/g-p-<pid>/c/<id>`) are now matched: `conversation_id()`
  and the tab matcher previously recognized only a root `/c/<id>` path, so every consult run
  inside a ChatGPT **project** failed to record/pin its thread. The id is now matched as a path
  segment anywhere in the pathname (still pathname-only, so a `?x=/c/<id>` query spoof can't hit).
- **Model auto-select reaching the Pro tier**: the menu-item click matched the first line
  exactly, but ChatGPT labels the top effort tier `Pro Extended` (there is no bare `Pro` item),
  so a `Pro` target could never click it and selection failed closed on a switcher sitting on
  Medium. The click now uses the same Pro-family prefix rule as the confirm check.

### Renamed
- Project is now **Open Claude GPT** (`open-claude-gpt`). The `cgc` CLI and `CGC_*`
  environment prefix are unchanged.

### Changed
- Default model tier is now **`Pro`** (matches any Pro tier ChatGPT offers) instead
  of `Pro Extended`; override with `CGC_MODEL` / `--model`.

### Added
- Open-source packaging: `install.sh` / `uninstall.sh`, `bin/cgc` CLI dispatcher,
  and `cgc doctor` health check (deps, browser, debug port, login, scratch, skill
  files, config; `--deep` and `--json` modes).
- Full environment-based configuration — `CGC_PROJECT_URL`, `CGC_MODEL`,
  `CGC_PORT`, `CGC_PROFILE`, `CGC_CHROME`, `CGC_STATE_DIR` — with `.env.example`.
- Cross-platform browser auto-detection (Chrome/Chromium/Edge on macOS + Linux).
- Docs: install, configuration (incl. prompt customization), architecture,
  security model, troubleshooting.
- CI: parse + shell-syntax + doctor + no-personal-identifier checks.

- `CGC_AUTO_MODEL` toggle: auto-pick the model tier before every send and fail
  closed if it can't be selected (on by default), or turn it off to send on
  whatever the composer shows.
- More example walkthroughs: plan a feature, hard reasoning / proof, architecture
  decision, research-backed decision, stuck-bug second opinion, config recipes
  (plus `--output-file` spec stubs).

### Changed
- All host-/account-specific values moved out of the scripts into the environment;
  the repo ships no hard-coded identity.
- Repositioned around **using your ChatGPT Pro subscription with Claude Code** for
  **planning, hard reasoning, and review** — dropped the "frontier model / ~7× cost"
  framing in favor of the subscription + three-pillars story.
- `deliver` now resolves a commit's associated PR via `commits/<sha>/pulls` and
  leads with that public PR link even for `--ref <sha>` and the auto-detect
  gist-fallback — a pushed commit with a PR never falls back to a gist.
