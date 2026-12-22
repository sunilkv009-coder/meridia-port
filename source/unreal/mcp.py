"""Tiny client for the local Unreal MCP server.
  py mcp.py tools                      list MCP tools
  py mcp.py call <tool> <args.json>    raw tools/call
  py mcp.py ts <toolset> <tool> <args.json>   call a toolset tool through call_tool
  py mcp.py py <script.py>             run Python inside the editor
"""
import json, sys, urllib.request
URL = "http://127.0.0.1:8000/mcp"
sid = None
def rpc(method, params=None, note=False, timeout=900):
    global sid
    body = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if not note: body["id"] = 1
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid: h["Mcp-Session-Id"] = sid
    with urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), h), timeout=timeout) as r:
        sid = r.headers.get("Mcp-Session-Id") or sid
        t = r.read().decode("utf-8", "replace")
    if note or not t.strip(): return None
    if not t.lstrip().startswith("{"):
        ev = [json.loads(l[5:]) for l in t.splitlines() if l.startswith("data:") and l[5:].strip()]
        return next((e for e in ev if e.get("id") == 1), ev)
    return json.loads(t)
def show(r):
    res = r.get("result", r) if isinstance(r, dict) else r
    if isinstance(res, dict) and "content" in res:
        print("\n".join(c.get("text", "[%s]" % c.get("type")) for c in res["content"]))
        if res.get("isError"): sys.exit(2)
    else: print(json.dumps(res, indent=1))
init = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "port-build", "version": "1"}})
rpc("notifications/initialized", note=True)
a = sys.argv[1:]
if a[0] == "tools": show(init); show(rpc("tools/list"))
elif a[0] == "call": show(rpc("tools/call", {"name": a[1], "arguments": json.load(open(a[2], encoding="utf-8")) if len(a) > 2 else {}}))
elif a[0] == "ts": show(rpc("tools/call", {"name": "call_tool", "arguments": {"toolset_name": a[1], "tool_name": a[2], "arguments": json.load(open(a[3], encoding="utf-8")) if len(a) > 3 else {}}}))
elif a[0] == "py":
    src = open(a[1], encoding="utf-8").read()
    show(rpc("tools/call", {"name": "call_tool", "arguments": {"toolset_name": "editor_toolset.toolsets.python_scripting.PythonScriptingTools", "tool_name": "execute_python", "arguments": {"script": {"content": src, "language": "Python"}}}}))
