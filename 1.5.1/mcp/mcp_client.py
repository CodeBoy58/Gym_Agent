import subprocess
import json
import threading
import queue
import uuid
import time


class SimpleMCPClient:
    def __init__(self, command):

        self.process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            shell=True
        )

        self.response_queue = queue.Queue()

        threading.Thread(target=self._listen_stdout, daemon=True).start()

        # ⭐关键：初始化 MCP
        self._initialize()

    def _listen_stdout(self):
        while True:
            line = self.process.stdout.readline()
            if line:
                try:
                    data = json.loads(line.strip())
                    self.response_queue.put(data)
                except:
                    continue

    def _send(self, payload):
        message = json.dumps(payload)
        self.process.stdin.write(message + "\n")
        self.process.stdin.flush()

    def _wait_response(self, request_id):
        while True:
            resp = self.response_queue.get()
            if resp.get("id") == request_id:
                return resp

    # ================= 初始化 =================
    def _initialize(self):
        request_id = str(uuid.uuid4())

        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "simple-client",
                    "version": "1.0"
                }
            }
        }

        self._send(payload)
        self._wait_response(request_id)

        # 通知 initialized
        self._send({
            "jsonrpc": "2.0",
            "method": "initialized",
            "params": {}
        })

        time.sleep(0.5)  # 给 server 一点时间

    # ================= list_tools =================
    def list_tools(self):
        request_id = str(uuid.uuid4())

        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/list",
            "params": {}
        }

        self._send(payload)
        resp = self._wait_response(request_id)

        return resp.get("result")

    # ================= call_tool =================
    def call_tool(self, tool_name, arguments):
        request_id = str(uuid.uuid4())

        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }

        self._send(payload)
        resp = self._wait_response(request_id)

        result = resp.get("result")

        if not result:
            return None

        # MCP 标准解析
        if "content" in result:
            texts = []
            for item in result["content"]:
                if item.get("type") == "text":
                    texts.append(item.get("text", ""))
            
            text = "\n".join(texts)

            try:
                return json.loads(text)   # ⭐ 关键
            except:
                return text

        return str(result)