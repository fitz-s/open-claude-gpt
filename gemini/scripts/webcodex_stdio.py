#!/usr/bin/env python3
"""stdio <-> HTTP bridge so the Gemini app's Local MCP (stdio only) can reach the local WebCodex
MCP server at 127.0.0.1:56242/mcp. Reads WEBCODEX_TOKEN from WebCodex's own env file at runtime, so
the token never sits in Gemini's config. Each JSON-RPC line from stdin is POSTed (Streamable HTTP);
the reply (JSON or SSE `data:` lines) is written back to stdout, one message per line."""
import json, os, sys, urllib.request

ENV = os.path.expanduser("~/Library/Application Support/dev.webcodex.desktop/runtime/local/webcodex.env")
URL = os.environ.get("WEBCODEX_MCP_URL", "http://127.0.0.1:56242/mcp")


def token():
    with open(ENV) as f:
        for line in f:
            k, _, v = line.strip().partition("=")
            if k == "WEBCODEX_TOKEN":
                return v.strip().strip('"').strip("'")
    raise SystemExit("webcodex_stdio: WEBCODEX_TOKEN missing")


def surface(raw):
    """WebCodex returns a tool's real result in structuredContent and only a placeholder line in
    content. Gemini reads content alone, so put the structured result there as JSON text (the MCP
    spec's backwards-compatible form)."""
    try:
        m = json.loads(raw)
    except ValueError:
        return raw
    r = m.get("result") if isinstance(m, dict) else None
    if isinstance(r, dict) and r.get("structuredContent") is not None:
        r["content"] = [{"type": "text", "text": json.dumps(r["structuredContent"], ensure_ascii=False)}]
        return json.dumps(m, ensure_ascii=False)
    return raw


def main():
    tok, session = token(), None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for line in sys.stdin:
        if not line.strip():
            continue
        msg = json.loads(line)
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
             "Authorization": "Bearer " + tok}
        if session:
            h["Mcp-Session-Id"] = session
        req = urllib.request.Request(URL, data=line.encode(), headers=h, method="POST")
        try:
            with opener.open(req, timeout=600) as r:
                session = r.headers.get("Mcp-Session-Id") or session
                body = r.read().decode()
                ctype = r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            if "id" in msg:
                print(json.dumps({"jsonrpc": "2.0", "id": msg["id"],
                                  "error": {"code": -32000, "message": f"WebCodex HTTP {e.code}"}}), flush=True)
            continue
        if "event-stream" in ctype:
            for l in body.splitlines():
                if l.startswith("data:") and l[5:].strip():
                    print(surface(l[5:].strip()), flush=True)
        elif body.strip():
            print(surface(body.strip()), flush=True)


if __name__ == "__main__":
    main()
