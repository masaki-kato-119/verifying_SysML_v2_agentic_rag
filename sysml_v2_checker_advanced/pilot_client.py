"""参照実装（Pilot）の MCP サーバーを stdio で呼ぶ、小さなクライアント（任意）。

環境変数 SYSML_PILOT_MCP に、`validate_sysml` を持つ MCP サーバー（sysml-mcp-server）の起動のコマンドを書くと、
review_sysml_model がその検証もまとめて返す。書かなければ何も起動せず、チェッカーだけで動く。

- コマンドは JSON の配列（`["C:/pilot/python.exe", "-m", "sysml_mcp.server"]`）か、実行ファイルのパス 1 つ。
- サーバーは初めて使うときに起動し、このプロセスが終わるまで使い回す（JVM の起動が数秒かかるため）。
  終わるときは標準入力を閉じて、サーバー自身に後始末をさせる。
"""

from __future__ import annotations

import atexit
import json
import os
import queue
import subprocess
import threading
import time
from typing import Any, Dict, List, Optional

ENV = "SYSML_PILOT_MCP"
TIMEOUT_SECONDS = 120.0


class PilotError(Exception):
    """Pilot の MCP サーバーを使えなかった（起動の失敗・時間切れ・エラー応答）。"""


def command_from_env() -> Optional[List[str]]:
    value = (os.environ.get(ENV) or "").strip()
    if not value:
        return None
    if value.startswith("["):
        try:
            argv = json.loads(value)
        except ValueError as error:
            raise PilotError(f"{ENV} の JSON を読めません: {error}") from error
        if not argv or not all(isinstance(a, str) for a in argv):
            raise PilotError(f"{ENV} は文字列の配列にしてください")
        return argv
    return [value.strip('"')]


class PilotClient:
    def __init__(self, argv: List[str], timeout: float = TIMEOUT_SECONDS):
        self.argv, self.timeout = argv, timeout
        self._proc: Optional[subprocess.Popen] = None
        self._lines: "queue.Queue[Optional[str]]" = queue.Queue()
        self._id = 0
        self._lock = threading.Lock()

    def _start(self) -> None:
        try:
            self._proc = subprocess.Popen(
                self.argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                encoding="utf-8", bufsize=1)
        except OSError as error:
            raise PilotError(f"Pilot の MCP サーバーを起動できません: {error}") from error
        self._lines = queue.Queue()
        threading.Thread(target=self._read, args=(self._proc, self._lines), daemon=True).start()
        self._request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                     "clientInfo": {"name": "sysml-v2-checker", "version": "1.0.0"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    @staticmethod
    def _read(proc: subprocess.Popen, lines: "queue.Queue[Optional[str]]") -> None:
        try:
            for line in proc.stdout:
                lines.put(line)
        except (OSError, ValueError):
            pass
        lines.put(None)

    def _send(self, message: Dict[str, Any]) -> None:
        try:
            # ASCII だけの JSON にして、相手の標準入力の文字コードに左右されないようにする
            self._proc.stdin.write(json.dumps(message) + "\n")
            self._proc.stdin.flush()
        except (OSError, ValueError) as error:
            raise PilotError(f"Pilot の MCP サーバーに送れません: {error}") from error

    def _request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        self._id += 1
        self._send({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                line = self._lines.get(timeout=max(0.0, deadline - time.monotonic()))
            except queue.Empty:
                raise PilotError(f"Pilot の MCP サーバーが {self.timeout:.0f} 秒以内に答えませんでした") from None
            if line is None:
                raise PilotError("Pilot の MCP サーバーが終了しました")
            try:
                message = json.loads(line)
            except ValueError:
                continue  # JSON でない行（ログなど）は読み飛ばす
            if isinstance(message, dict) and message.get("id") == self._id and "method" not in message:
                if "error" in message:
                    raise PilotError(str((message["error"] or {}).get("message")))
                return message.get("result") or {}

    def validate_folder(self, directory: str) -> Dict[str, Any]:
        """validate_sysml に directory を渡した結果。{ok, errors, warnings, checked, files: [{file, issues}], ...}"""
        with self._lock:
            try:
                if self._proc is None or self._proc.poll() is not None:
                    self._start()
                result = self._request("tools/call", {"name": "validate_sysml", "arguments": {"directory": directory}})
            except PilotError:
                self.close()  # 途中の応答が残ったまま使い回さない
                raise
        data = result.get("structuredContent")
        if not isinstance(data, dict):
            text = next((c.get("text") for c in result.get("content") or [] if c.get("type") == "text"), "")
            if result.get("isError"):
                raise PilotError(text[:300])
            try:
                data = json.loads(text)
            except ValueError:
                raise PilotError(f"Pilot の MCP サーバーの答えを読めません: {text[:200]}") from None
        if result.get("isError") or not isinstance(data.get("files"), list):
            raise PilotError(f"Pilot の MCP サーバーの答えが想定と違います: {str(data)[:200]}")
        return data

    def close(self) -> None:
        proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            proc.stdin.close()
            proc.wait(timeout=10)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            proc.kill()


_client: Optional[PilotClient] = None


def shared_client() -> Optional[PilotClient]:
    """環境変数で決まるクライアント（プロセスに 1 つ）。設定が無ければ None。"""
    global _client
    argv = command_from_env()
    if argv is None:
        return None
    if _client is None or _client.argv != argv:
        if _client is not None:
            _client.close()
        _client = PilotClient(argv)
        atexit.register(_client.close)
    return _client
