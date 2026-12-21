"""生成されたフォルダを Pilot 実装で検証する（MCP の validate_sysml に directory を渡したときと同じ）。

sysml-mcp-server の venv の Python で実行する（run.py measure が呼ぶ）:

    C:\\test\\SysMLv2_pilot\\sysml-mcp-server\\.venv\\Scripts\\python.exe -I eval/generation/pilot_validate.py <folder>...

各フォルダに pilot.json = {pilot_version, errors, warnings, syntax_errors, files: {名前: {...}}, hidden, unindexed}
を書く。時間切れなどは {"failed": "..."}。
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
            out = folder / "pilot.json"
            if not paths:
                out.write_text(json.dumps({"pilot_version": version, "failed": "no .sysml files"}), encoding="utf-8")
                continue
            files = [SysMLFile(path=p.name, text=p.read_text(encoding="utf-8")) for p in paths]
            try:
                r = service.validate_files(files, targets=[p.name for p in paths])
            except DaemonError as error:
                out.write_text(json.dumps({"pilot_version": version, "failed": str(error)[:300]}, ensure_ascii=False),
                               encoding="utf-8")
                print(f"failed {folder.name}: {str(error)[:80]}", flush=True)
                continue
            result = {"pilot_version": version, "errors": 0, "warnings": 0, "syntax_errors": 0, "files": {},
                      "hidden": r.get("hiddenFiles", []), "unindexed": r.get("unindexedFiles", [])}
            for f in r["files"]:
                issues = [{k: i.get(k) for k in ("severity", "line", "column", "syntax_error", "message")}
                          for i in f.get("issues", [])]
                errors = sum(1 for i in issues if i["severity"] == "error")
                warnings = sum(1 for i in issues if i["severity"] == "warning")
                syntax = sum(1 for i in issues if i.get("syntax_error"))
                result["files"][f["path"]] = {"errors": errors, "warnings": warnings, "syntax_errors": syntax,
                                              "issues": issues}
                result["errors"] += errors
                result["warnings"] += warnings
                result["syntax_errors"] += syntax
            out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"{folder.parent.name}/{folder.name}: errors {result['errors']}", flush=True)
    finally:
        daemon.close()


if __name__ == "__main__":
    main()
