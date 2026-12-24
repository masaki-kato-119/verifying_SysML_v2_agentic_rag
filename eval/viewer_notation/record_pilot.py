"""見本のモデルを Pilot に描かせ、図の定義（PlantUML）を pilot/ に記録する。

viewer の表記を Pilot と比べる compare.py の正解になる。sysml-mcp-server の venv の Python で実行する:

    C:\\test\\SysMLv2_pilot\\sysml-mcp-server\\.venv\\Scripts\\python.exe -I eval/viewer_notation/record_pilot.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    from sysml_mcp.backend import Config, SysMLDaemon, SysMLService

    daemon = SysMLDaemon(Config.from_env())
    service = SysMLService(daemon)
    failed = 0
    try:
        for path in sorted((HERE / "samples").glob("*.sysml")):
            r = service.render(path.read_text(encoding="utf-8"), model_name=path.stem, auto=False,
                               with_plantuml=True, main_puml_only=True)
            if not r["ok"] or not r["diagrams"][0].get("plantuml"):
                failed += 1
                print(path.name, "NG", [i for i in r["issues"] if i["severity"] == "error"] or r["diagrams"])
                continue
            # リンク（要素の uuid）は毎回変わるので落とす
            puml = re.sub(r" ?\[\[psysml:[^\]]*\]\]", "", r["diagrams"][0]["plantuml"]).replace("\r\n", "\n")
            (HERE / "pilot" / f"{path.stem}.puml").write_text(puml, encoding="utf-8", newline="\n")
            print(path.name, "ok")
    finally:
        daemon.close()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
