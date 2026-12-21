"""接点マップ（自己完結HTML）を生成する。build_outputs.py の後に実行する。

入力: pilot_graph.json, map_template.html
出力: pilot_map.html
"""
import json, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
data = json.loads((HERE / "pilot_graph.json").read_text(encoding="utf-8"))
payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
html = (HERE / "map_template.html").read_text(encoding="utf-8").replace("__DATA__", payload, 1)
(HERE / "pilot_map.html").write_text(html, encoding="utf-8")
print("pilot_map.html", len(html), "bytes")
