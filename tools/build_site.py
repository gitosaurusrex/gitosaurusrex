"""Assemble the public console with the aggregate snapshot embedded for offline use."""
import argparse
import json
from pathlib import Path
import re

parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
args = parser.parse_args()
source = Path(__file__).resolve().parents[1] / "docs"
data = (source / "telemetry.json").read_text(encoding="utf-8")
json.loads(data)
template = (source / "index.html").read_text(encoding="utf-8")
pattern = r'(<script type="application/json" id="telemetry">).*?(</script>)'
html, changes = re.subn(pattern, lambda m: m[1]+data.replace("<","\\u003c")+m[2],template,flags=re.S)
if changes != 1:
    raise ValueError("Expected one telemetry data block.")
args.output.mkdir(parents=True, exist_ok=True)
(args.output / "index.html").write_text(html, encoding="utf-8")
(args.output / "telemetry.json").write_text(data, encoding="utf-8")
