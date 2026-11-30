"""Assemble the public console with the aggregate snapshot embedded for offline use."""
import argparse
import json
from pathlib import Path
import re
from public_projects import apply_descriptions, discover

parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
parser.add_argument("--discover-public", metavar="OWNER")
args = parser.parse_args()
source = Path(__file__).resolve().parents[1] / "docs"
data = (source / "telemetry.json").read_text(encoding="utf-8")
json.loads(data)
template = (source / "index.html").read_text(encoding="utf-8")
pattern = r'(<script type="application/json" id="telemetry">).*?(</script>)'
html, changes = re.subn(pattern, lambda m: m[1]+data.replace("<","\\u003c")+m[2],template,flags=re.S)
if changes != 1:
    raise ValueError("Expected one telemetry data block.")
overrides = json.loads((source.parent / "project-descriptions.json").read_text(encoding="utf-8"))
def registry(match):
    projects = json.loads(match[2])
    if args.discover_public:
        projects = discover(projects, args.discover_public)
    projects = apply_descriptions(projects, overrides)
    return match[1]+json.dumps(projects, ensure_ascii=True).replace("<","\\u003c")+match[3]

html, changes = re.subn(r'(<script type="application/json" id="projects">)(.*?)(</script>)',
                        registry, html, flags=re.S)
if changes != 1:
    raise ValueError("Expected one project registry.")
args.output.mkdir(parents=True, exist_ok=True)
(args.output / "index.html").write_text(html, encoding="utf-8")
(args.output / "telemetry.json").write_text(data, encoding="utf-8")
