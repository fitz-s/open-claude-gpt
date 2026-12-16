"""The Gemini research lane (gemini/): queueing, idempotency, the fixed prompt, the send guard and
parallel rounds.

No Gemini app is involved: the accessibility driver is replaced by a stub that plays the app's
side, so the daemon's send path (Task mode, Neon, re-check before Submit) runs end to end offline."""
import importlib.util
import json
import os
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GC = os.path.join(ROOT, "gemini", "scripts", "gc.py")


def load(tmp_path, monkeypatch, gax=None):
    monkeypatch.setenv("GC_EXCHANGE", str(tmp_path / "x"))
    monkeypatch.setenv("GC_CONFIG", str(tmp_path / "config"))
    monkeypatch.setenv("GC_DEADLINE_S", "5")
    if gax:
        monkeypatch.setenv("GC_GAX", gax)
    spec = importlib.util.spec_from_file_location("gc_lane", GC)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    return m


def run(tmp_path, *args):
    env = {**os.environ, "GC_EXCHANGE": str(tmp_path / "x"), "GC_CONFIG": str(tmp_path / "config"),
           "CLAUDE_CONFIG_DIR": str(tmp_path / "claude")}
    env.pop("GC_ENABLED", None)
    return subprocess.run([sys.executable, GC, *args], capture_output=True, text=True, env=env)


def fire(tmp_path, *args):
    p = run(tmp_path, "fire", *args)
    return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])


def test_fire_writes_fixed_prompt_with_task_last(tmp_path):
    rc, env = fire(tmp_path, "--title", "T", "--task", "What changed in X?", "--request-key", "k1")
    assert rc == 0 and env["state"] == "queued"
    q = open(env["question_path"]).read()
    # The fixed template carries effort, date anchor and grounding; the caller's question comes last,
    # before only the answer format and the self-check.
    assert "Think very hard before answering" in q and "maximum reasoning effort" in q
    assert "Today is " in q and "UNVERIFIED" in q and "parallel background\n  subagent" in q
    assert q.index("## Rules") < q.index("## Question") < q.index("What changed in X?") < q.index("## Answer format")


def test_attach_copies_the_file_into_the_exchange_and_names_it(tmp_path):
    doc = tmp_path / "filing.pdf"
    doc.write_bytes(b"%PDF-1.4 v1")
    _, a = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "a1", "--attach", str(doc))
    q = open(a["question_path"]).read()
    copy = a["question_path"][:-3] + ".files/1-filing.pdf"
    assert open(copy, "rb").read() == b"%PDF-1.4 v1"
    assert copy in q and q.index(copy) < q.index("## Question")
    doc.write_bytes(b"%PDF-1.4 v2")       # same key, changed file: a different request
    rc, b = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "a1", "--attach", str(doc))
    assert rc == 2 and b["code"] == "request_key_conflict"
    rc, c = fire(tmp_path, "--title", "T", "--task", "Q", "--attach", str(tmp_path / "missing.pdf"))
    assert rc == 2 and c["code"] == "invalid_request"


def test_request_key_is_idempotent_and_refuses_a_changed_question(tmp_path):
    _, a = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "same")
    _, b = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "same")
    assert b["rid"] == a["rid"] and b["idempotent"]
    rc, c = fire(tmp_path, "--title", "T", "--task", "Q2", "--request-key", "same")
    assert rc == 2 and c["code"] == "request_key_conflict"


def test_mention_is_recorded_and_part_of_identity(tmp_path):
    _, a = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "m1", "--mention", "webcodex")
    s = json.load(open(tmp_path / "x" / "state" / (a["rid"] + ".json")))
    assert s["mentions"] == ["webcodex"]
    rc, b = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "m1")
    assert rc == 2   # same key without the connector is a different request


STUB = r'''#!/usr/bin/env python3
# Plays the Gemini app for gc.py: state lives in a JSON file next to this script.
import json, os, sys
st_path = os.path.join(os.path.dirname(__file__), "app.json")
st = json.load(open(st_path))
cmd = sys.argv[1]
log = st.setdefault("log", []); log.append(sys.argv[1:])
out = ""
if cmd == "busy": out = "busy" if st["mode"] == "running" or st.get("chat_streaming") else "idle"
elif cmd == "press":
    t = sys.argv[2]
    if t == "New chat": st["mode"] = st.get("new_chat_mode", "chat"); out = "pressed"
    elif t.endswith(", Choose model"): st["picker_open"] = True; out = "pressed"
    elif t.startswith("Deeper analysis, 4 "): st["model"] = t.split(" 4 ")[1] if not st.get("model_stuck") else st["model"]; out = "pressed"
    else: out = "pressed"
elif cmd == "menu": st["mode"] = "task" if not st.get("task_stuck") else st["mode"]; out = "pressed"
elif cmd == "placeholder": out = {"task": "Assign a task", "running": "What's next?"}.get(st["mode"], "Ask Gemini")
elif cmd == "dump":
    label = st["model"] + ("" if st["mode"] == "task" else " High")
    out = "AXButton||%s, Choose model|\n" % label
    if st.get("picker_open"):
        out += "AXButton||Everyday help, 4 Hydrogen|\nAXButton||Deeper analysis, 4 Neon|\n"
elif cmd == "settext": st["kick"] = open(sys.argv[2]).read(); out = "set %d chars" % len(st["kick"])
elif cmd == "submit":
    st["submitted"] = {"mode": st["mode"], "model": st["model"]}; st["mode"] = "running"; out = "submitted"
    rid = st["kick"].split()[3].rstrip(".")
    st.setdefault("sent", []).append(rid)
    if st.get("answer_now", True):
        open(os.path.join(st["outbox"], rid + ".md"), "w").write("answer")
json.dump(st, open(st_path, "w"))
print(out)
'''


@pytest.fixture
def app(tmp_path):
    d = tmp_path / "app"
    d.mkdir()
    gax = d / "gax"
    gax.write_text(STUB)
    gax.chmod(gax.stat().st_mode | stat.S_IEXEC)
    state = {"mode": "chat", "model": "Hydrogen", "outbox": str(tmp_path / "x" / "outbox")}
    (d / "app.json").write_text(json.dumps(state))

    def read():
        return json.loads((d / "app.json").read_text())

    def set_(**kw):
        s = read(); s.update(kw); (d / "app.json").write_text(json.dumps(s))
    return str(gax), read, set_


def test_daemon_sends_only_in_task_mode_on_neon(tmp_path, monkeypatch, app):
    gax, read, _ = app
    _, env = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "d1")
    m = load(tmp_path, monkeypatch, gax)
    assert m.send(env["rid"]) == "sent"
    assert read()["submitted"] == {"mode": "task", "model": "Neon"}
    assert m._sweep() == 0 and m._state(env["rid"])["state"] == "answered"
    assert m._state(env["rid"])["model"] == "Neon"


def test_daemon_refuses_to_send_when_neon_cannot_be_selected(tmp_path, monkeypatch, app):
    gax, read, set_ = app
    set_(model_stuck=True)
    _, env = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "d2")
    m = load(tmp_path, monkeypatch, gax)
    assert m.send(env["rid"]) == "failed"
    assert "submitted" not in read()
    assert "could not select model Neon" in m._state(env["rid"])["detail"]


def test_daemon_refuses_to_send_outside_task_mode(tmp_path, monkeypatch, app):
    gax, read, set_ = app
    set_(task_stuck=True)
    _, env = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "d3")
    m = load(tmp_path, monkeypatch, gax)
    assert m.send(env["rid"]) == "failed"
    assert "submitted" not in read()


def test_kick_names_mentioned_connectors(tmp_path, monkeypatch, app):
    gax, read, _ = app
    _, env = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "d4", "--mention", "webcodex")
    m = load(tmp_path, monkeypatch, gax)
    m.send(env["rid"])
    assert "@webcodex" in read()["kick"]


def test_rounds_run_in_parallel_up_to_the_cap(tmp_path, monkeypatch, app):
    # Gemini answers nothing yet: the daemon keeps sending new Task chats until PARALLEL are in
    # flight, then holds the rest; an answer (or a .failed note) frees a slot.
    gax, read, set_ = app
    set_(answer_now=False)
    rids = [fire(tmp_path, "--title", "T", "--task", f"Q{i}", "--request-key", f"p{i}")[1]["rid"]
            for i in range(4)]
    monkeypatch.setenv("GC_PARALLEL", "3")
    m = load(tmp_path, monkeypatch, gax)
    outbox = tmp_path / "x" / "outbox"
    slept = []

    def tick(seconds):
        if seconds != 5:                                 # only the daemon's idle wait, not a UI pause
            return
        slept.append(1)
        if len(slept) == 1:
            assert read()["sent"] == rids[:3]            # three in flight, the fourth held
            (outbox / (rids[1] + ".md")).write_text("answer")
            (outbox / (rids[0] + ".failed")).write_text("source is paywalled")
        elif len(slept) == 2:
            assert read()["sent"] == rids                # a slot freed: the fourth went out
            for r in (rids[2], rids[3]):
                (outbox / (r + ".md")).write_text("answer")
    monkeypatch.setattr(m.time, "sleep", tick)
    m.cmd_daemon(type("A", (), {"once": True})())
    assert [m._state(r)["state"] for r in rids] == ["failed", "answered", "answered", "answered"]
    assert m._state(rids[0])["detail"] == "Gemini: source is paywalled"


def test_a_streaming_chat_reply_holds_the_send(tmp_path, monkeypatch, app):
    # A running Task chat of ours never blocks the next round; the user's Chat-mode reply does.
    gax, read, set_ = app
    _, env = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "h1")
    m = load(tmp_path, monkeypatch, gax)
    set_(chat_streaming=True)
    assert m.send(env["rid"]) == "queued" and "submitted" not in read()
    set_(chat_streaming=False, mode="running")
    assert m.send(env["rid"]) == "sent"


def test_many_agents_firing_one_key_at_once_queue_one_round(tmp_path):
    with ThreadPoolExecutor(8) as ex:
        envs = list(ex.map(lambda _: fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "race")[1],
                           range(8)))
    assert len({e["rid"] for e in envs}) == 1
    assert len(os.listdir(tmp_path / "x" / "inbox")) == 1


def test_bridge_surfaces_structured_content():
    spec = importlib.util.spec_from_file_location("wb", os.path.join(ROOT, "gemini", "scripts", "webcodex_stdio.py"))
    wb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wb)
    raw = json.dumps({"jsonrpc": "2.0", "id": 3, "result": {
        "content": [{"type": "text", "text": "WebCodex tool completed successfully."}],
        "structuredContent": {"version": "0.4.1"}}})
    out = json.loads(wb.surface(raw))
    assert json.loads(out["result"]["content"][0]["text"]) == {"version": "0.4.1"}
    assert wb.surface("not json") == "not json"


def test_skill_frontmatter_names_the_skill():
    yaml = pytest.importorskip("yaml")
    txt = open(os.path.join(ROOT, "gemini", "SKILL.md"), encoding="utf-8").read()
    d = yaml.safe_load(txt.split("---", 2)[1])
    assert d["name"] == "gemini-consult" and len(d["description"]) <= 1024, d


def test_off_refuses_fires_and_note_says_so(tmp_path):
    assert json.loads(run(tmp_path, "off").stdout)["enabled"] is False
    rc, env = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "off1")
    assert rc == 3 and env["code"] == "disabled"
    assert not (tmp_path / "x" / "inbox").exists()
    assert "OFF" in run(tmp_path, "note").stdout
    assert json.loads(run(tmp_path, "on").stdout)["enabled"] is True
    assert fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "off1")[0] == 0
    assert "OFF" not in run(tmp_path, "note").stdout


def test_off_holds_queued_rounds_in_the_sender(tmp_path, monkeypatch, app):
    gax, read, _ = app
    _, env = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "hold")
    run(tmp_path, "off")
    m = load(tmp_path, monkeypatch, gax)
    m.cmd_daemon(type("A", (), {"once": True})())
    assert "submitted" not in read() and m._status(env["rid"]) == "queued"


def test_hook_is_idempotent_and_removable(tmp_path):
    settings = tmp_path / "claude" / "settings.json"
    settings.parent.mkdir()
    other = {"type": "command", "command": "echo other"}
    settings.write_text(json.dumps({"hooks": {"SessionStart": [{"matcher": "", "hooks": [other]}]}}))
    assert json.loads(run(tmp_path, "hook").stdout)["hook"] == "added"
    assert json.loads(run(tmp_path, "hook").stdout)["hook"] == "unchanged"
    groups = json.loads(settings.read_text())["hooks"]["SessionStart"]
    cmds = [h["command"] for g in groups for h in g["hooks"]]
    assert cmds.count("echo other") == 1 and sum("gc.py' note" in c for c in cmds) == 1
    assert json.loads(run(tmp_path, "hook", "--remove").stdout)["hook"] == "removed"
    assert json.loads(settings.read_text())["hooks"]["SessionStart"] == [{"matcher": "", "hooks": [other]}]


def test_question_forbids_approval_gated_network_code(tmp_path):
    _, env = fire(tmp_path, "--title", "T", "--task", "Q", "--request-key", "ap1")
    q = (tmp_path / "x" / "inbox" / (env["rid"] + ".md")).read_text()
    assert "Never wait for approval" in q and "run no command" in q
    assert "query a public API" not in q
