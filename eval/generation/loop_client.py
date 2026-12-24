"""書く → 検証 → 直すの流れ（F4）を評価で使うためのクライアント。

チェッカーの MCP サーバーを HTTP（127.0.0.1 だけ）で 1 つ立て、書き手の LLM（サブエージェント）は次のコマンドで
ツールを呼ぶ（サーバーと Pilot の起動の時間を毎回払わないため。ツールの中身は stdio のサーバーと同じ）。

    .venv\\Scripts\\python.exe -I eval\\generation\\loop_client.py serve
    .venv\\Scripts\\python.exe -I eval\\generation\\loop_client.py prompt <課題> <フォルダ>
    .venv\\Scripts\\python.exe -I eval\\generation\\loop_client.py guide
    .venv\\Scripts\\python.exe -I eval\\generation\\loop_client.py lookup <名前> [フォルダ]
    .venv\\Scripts\\python.exe -I eval\\generation\\loop_client.py review <フォルダ> [--start]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
PORT = int(os.environ.get("SYSML_LOOP_PORT", "8791"))


def serve() -> None:
    from run import PILOT_PYTHON

    os.environ.setdefault("SYSML_PILOT_MCP", json.dumps([PILOT_PYTHON, "-m", "sysml_mcp.server"]))
    from sysml_v2_checker_advanced.mcp_server import mcp

    mcp.run(transport="http", host="127.0.0.1", port=PORT, show_banner=False)


async def call(tool: str, arguments: dict) -> str:
    from fastmcp import Client

    async with Client(f"http://127.0.0.1:{PORT}/mcp", timeout=600) as client:
        if tool == "write_sysml_model":
            return (await client.get_prompt(tool, arguments)).messages[0].content.text
        result = await client.call_tool(tool, arguments)
        return result.content[0].text


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("serve")
    sub.add_parser("guide")
    p = sub.add_parser("prompt")
    p.add_argument("task")
    p.add_argument("directory")
    p = sub.add_parser("lookup")
    p.add_argument("name")
    p.add_argument("directory", nargs="?")
    p = sub.add_parser("review")
    p.add_argument("directory")
    p.add_argument("--start", action="store_true")
    args = ap.parse_args()
    if args.cmd == "serve":
        serve()
    elif args.cmd == "guide":
        print(asyncio.run(call("get_sysml_writing_guide", {})))
    elif args.cmd == "prompt":
        import measure

        spec = measure.load_tasks(ids=[args.task])[0].spec
        print(asyncio.run(call("write_sysml_model", {"spec": spec, "directory": args.directory})))
    elif args.cmd == "lookup":
        arguments = {"name": args.name, **({"directory": args.directory} if args.directory else {})}
        print(asyncio.run(call("lookup_sysml_name", arguments)))
    else:
        print(asyncio.run(call("review_sysml_model", {"directory": args.directory, "start": args.start})))


if __name__ == "__main__":
    main()
