import json
import os
import select
import subprocess

env = os.environ.copy()
env.update({"ACEDATACLOUD_API_TOKEN": "fixture-token", "ACEDATACLOUD_API_BASE_URL": "http://127.0.0.1:9",
            "MCP_SERVER_URL": ""})
process = subprocess.Popen(["mcp-midjourney"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, env=env, text=True, bufsize=1)


def send(message):
    process.stdin.write(json.dumps(message) + "\n")
    process.stdin.flush()


def receive(request_id):
    while True:
        if not select.select([process.stdout], [], [], 30)[0]:
            raise TimeoutError("MCP response timed out")
        line = process.stdout.readline()
        if not line:
            raise RuntimeError("MCP exited before response")
        message = json.loads(line)
        if message.get("id") == request_id:
            if "error" in message:
                raise RuntimeError(message["error"])
            return message["result"]


try:
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-03-26", "capabilities": {},
        "clientInfo": {"name": "kilo-validation", "version": "1.0"},
    }})
    result = receive(1)
    assert result["serverInfo"]["icons"] == [
        {"src": "https://cdn.acedata.cloud/wto43b.png", "mimeType": "image/png"}
    ]
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = receive(2)["tools"]
    assert len(tools) == 16 and {"midjourney_imagine", "midjourney_get_task", "midjourney_list_actions"} <= {t["name"] for t in tools}
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "midjourney_list_actions", "arguments": {}}})
    assert not receive(3).get("isError", False)
    print(json.dumps({"tools": len(tools), "icon": result["serverInfo"]["icons"][0], "fixture_only": True}))
finally:
    process.terminate()
    process.wait(timeout=10)
