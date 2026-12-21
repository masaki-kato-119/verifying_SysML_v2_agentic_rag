"""生成されたフォルダの要求の追跡を Pilot 実装で取る（MCP の trace_sysml に directory を渡したときと同じ）。

sysml-mcp-server の venv の Python で実行する（trace_compare.py が呼ぶ）:

    C:\\test\\SysMLv2_pilot\\sysml-mcp-server\\.venv\\Scripts\\python.exe -I eval/generation/pilot_trace.py <folder>...

各フォルダに pilot_trace.json = {pilot_version, requirements: [...], allocations: [...]} を書く（形は
SysMLDaemon.trace の応答のまま。path はフォルダの中のファイル名）。失敗は {"failed": "..."}。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def folder_args(args: list[str]) -> list[str]:
    """フォルダの引数。`@ファイル` はファイルの各行（コマンドラインの長さの上限を避ける）。"""
    out: list[str] = []
    for arg in args:
        if arg.startswith("@"):
            out += [line.strip() for line in Path(arg[1:]).read_text(encoding="utf-8").splitlines() if line.strip()]
        else:
            out.append(arg)
    return out


def main() -> None:
    from sysml_mcp.backend import Config, DaemonError, SysMLDaemon, SysMLFile, SysMLService

    sys.stdout.reconfigure(encoding="utf-8")
    config = Config.from_env()
    version = Path(config.jar).name if hasattr(config, "jar") else "unknown"
    daemon = SysMLDaemon(config)
    service = SysMLService(daemon)
    try:
        for arg in folder_args(sys.argv[1:]):
            folder = Path(arg)
            paths = sorted(folder.glob("*.sysml"))
            out = folder / "pilot_trace.json"
            files = [SysMLFile(path=p.name, text=p.read_text(encoding="utf-8")) for p in paths]
            try:
                r = service.trace(files, [p.name for p in paths])
            except DaemonError as error:
                out.write_text(json.dumps({"pilot_version": version, "failed": str(error)[:300]}, ensure_ascii=False),
                               encoding="utf-8")
                print(f"failed {folder.name}: {str(error)[:80]}", flush=True)
                continue
            out.write_text(json.dumps({"pilot_version": version, "requirements": r.get("requirements", []),
                                       "allocations": r.get("allocations", [])}, ensure_ascii=False, indent=1),
                           encoding="utf-8")
            print(f"{folder.parent.name}/{folder.name}: {len(r.get('requirements', []))} requirements", flush=True)
    finally:
        daemon.close()


if __name__ == "__main__":
    main()
