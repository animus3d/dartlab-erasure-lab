"""Render the 27-site support witnesses from followup.json. No libraries."""
import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])
data = json.loads((folder / "followup.json").read_text())["27"]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 535" width="960" height="535">',
       '<rect width="960" height="535" rx="14" fill="#f5f8fa"/>',
       '<g font-family="system-ui, sans-serif" fill="#183044">']


def text(x, y, content, size=16, weight=500, anchor="start"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
               f'text-anchor="{anchor}">{content}</text>')


text(27, 38, "Which readings vanish at site 0 after a lost round?", 26, 700)
text(27, 68, "27 sites  ·  4 rounds  ·  each row omits one stride  ·  columns are reading origins", 17)
for x, color, label in [(28, "#acd2d7", "Reaches site 0"), (215, "#be4022", "Missing")]:
    svg.append(f'<rect x="{x}" y="84" width="17" height="17" rx="3" fill="{color}"/>')
    text(x+25, 98, label)
text(28, 128, "Constraint", 15, 700)
text(193, 128, "Lost", 15, 700, "middle")
text(865, 128, "Count", 15, 700, "middle")
text(920, 128, "Max", 15, 700, "middle")
for i in range(27):
    text(237+22*i, 128, str(i), 13, 600, "middle")
for group, (key, label) in enumerate([("free", "Unrestricted"), ("exact_intact", "Exact intact"),
                                       ("connected", "Connected")]):
    result = data[key]
    base = 139+123*group
    text(28, base+43, label, 17, 700)
    text(28, base+67, " · ".join(map(str, result["example"])), 15)
    text(920, base+59, str(result["m"]), 23, 700, "middle")
    for j, witness in enumerate(result["witnesses"]):
        y = base+27*j
        text(193, y+16, str(result["example"][j]), 16, 500, "middle")
        text(865, y+16, str(len(witness["missing_indices"])), 16, 600, "middle")
        for i in range(27):
            color = "#be4022" if i in witness["missing_indices"] else "#acd2d7"
            svg.append(f'<rect x="{228+22*i}" y="{y}" width="18" height="20" rx="3" fill="{color}"/>')
text(28, 519, "Worst underestimation = largest missing count / 27. Each block shows one optimal schedule.", 16)
svg.append("</g></svg>")
(folder / "missing.svg").write_text("\n".join(svg)+"\n")
