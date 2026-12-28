"""Recompose the existing profile art without duplicating any channel drawings."""
from pathlib import Path
import re
from xml.etree import ElementTree as ET
assets = Path(__file__).resolve().parents[1] / "assets"
# The 1120-unit wall has two 22-unit margins and two 20-unit gaps.
# Two square monitors and a 1:3 center panel share one height.
height = 444
top = 66
panel_width = height // 3
left = 22
right = 1120 - left - height
original = (assets / "agt-6000.svg").read_text(encoding="utf-8")
parts = original.split('<g style="--tone:')
if len(parts) != 9:
    raise ValueError("Expected eight displays in agt-6000.svg")
channels = ["<g style=\"--tone:" + s.split('<svg x="500"')[0].strip() for s in parts[1:]]
panel = original[original.index('<svg x="500"'):original.index('<g class="activation"')].strip()
panel = panel.replace('x="500" y="60.81" width="120" height="360"',
                      f'x="{560 - panel_width // 2}" y="{top}" width="{panel_width}" height="{height}"', 1)
head = parts[0].replace('1120 507', '1120 597').replace('height="507"', 'height="597"').replace('Eight displays flank a green oscilloscope.', 'Two displays cycle through eight channels around a green oscilloscope.')
head = re.sub(r'  \.rotates[^\n]+\n', '', head)
head = head.replace('2.2s backwards', '.88s backwards').replace('2.75s infinite','1.43s infinite').replace('stroke-opacity=".04"', 'stroke-opacity=".085"')
head = head.replace('</defs>', '''  <linearGradient id="roll" x2="0" y2="1">
  <stop stop-color="white" stop-opacity="0"/><stop offset=".92" stop-color="#f0fff8" stop-opacity=".125"/><stop offset="1" stop-color="white" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="ray"><stop stop-color="#c2edff" stop-opacity="0"/><stop offset=".5" stop-color="#ffffef"/><stop offset="1" stop-color="#c2edff" stop-opacity="0"/></linearGradient>
  <clipPath id="glass"><rect x=".5" y=".5" width="179" height="179" rx="11.3"/></clipPath>
</defs>''')
# One continuous timer. The incoming field opens after the previous field collapses.
head = head.replace('</style>', '''.feed,.lamp,.flyback,.roll{opacity:0}
.start{opacity:1}
@keyframes tune {
  0%{opacity:.7;transform:scale(.74,.006)}
  .48%{opacity:1;transform:scale(1,.045)}
  1.65%{transform:scale(1,1)}
  23.95%{transform:scale(1,1);opacity:1}
  24.8%{transform:scale(.99,.012);opacity:.91}
  25%,100%{opacity:0;transform:scale(.64,.005)}
}
@keyframes lead {0%,24.99%{opacity:1}25%,100%{opacity:0}}
@keyframes beam {0%,100%{opacity:.95}6%,93%{opacity:0}}
@keyframes sweep {0%{transform:translateY(-52px);opacity:.85}52%,100%{transform:translateY(185px);opacity:0}}
@keyframes ident {0%,12%,100%{opacity:0}13%,24.99%{opacity:1}25%,100%{opacity:0}}
@keyframes diagram {0%,12%,100%{opacity:1}13%,24.99%{opacity:0}25%,100%{opacity:1}}
@media(prefers-reduced-motion:no-preference){
  .feed.start{opacity:0}
  .feed{transform-origin:90px 90px;animation:tune 16s ease-in-out var(--phase) infinite}
  .lamp{animation:lead 16s linear var(--phase) infinite}
  .flyback{animation:beam 4s linear var(--boot) infinite}
  .roll{animation:sweep 4s linear var(--boot) infinite}
  .id-after .code{animation:ident 16s linear var(--phase) infinite}
  .id-after .diagram{animation:diagram 16s linear var(--phase) infinite}
  .id-first .code{animation:diagram 16s linear var(--phase) infinite}
  .id-first .diagram{animation:ident 16s linear var(--phase) infinite}
}
</style>''')
def bank(i, x, order, delay):
    label = f'<text x="{x+4}" y="48" font-weight="700" font-size="28" fill="#f0f1ec" letter-spacing="5">C {i}</text>'
    dots, screens = [], []
    for n, channel in enumerate(order):
        raw = channels[channel-1]
        tone = re.search(r'--tone:([^;]+);color:([^;]+)', raw)
        core = raw.split('<g class="crt">')[1].rsplit('</g>',2)[0].split('</svg>\n</g>')[0].rstrip()
        mode = 'chart'
        if 'rotates' in raw[:360]:
            mode = 'letters id-first' if channel in (3,5,8) else 'chart id-after'
        phase = delay + 4*n
        first = ' start' if n == 0 else ''
        pos = x + height - 128 + n*34
        dots.append(f'<path d="M{pos} 38h24" stroke="#344344" stroke-width="7"/><path class="lamp{first}" style="--phase:{phase}s" d="M{pos} 38h24" stroke="#bae4dd" stroke-width="7"/>')
        screens.append(f'<g class="feed {mode}{first}" style="--phase:{phase}s;--tone:{tone[1]};color:{tone[2]}">{core}</g>')
    return label+''.join(dots)+f'''
<svg x="{x}" y="{top}" width="{height}" height="{height}" viewBox="0 0 180 180" style="--boot:{delay}s">
  <g clip-path="url(#glass)">
  {''.join(screens)}
  <rect class="roll" width="180" height="51" fill="url(#roll)"/>
  <rect class="flyback" x="3" width="174" height="1.45" y="89.275" fill="url(#ray)"/>
  </g>
</svg>'''
footer = '''<g class="activation" transform="translate(0 -13)" fill="#b0dedd">
  <path d="M23 565H253M867 565H1097" stroke="#405959" stroke-width="3"/>
  <g class="activation-label">
    <text x="535" y="576" font-size="32" font-weight="700" text-anchor="middle" letter-spacing="3" textLength="504" lengthAdjust="spacingAndGlyphs">TAP ANYWHERE TO ACTIVATE</text>
    <path d="M807 578l25-25m-24 0h24v24" stroke="#b0dedd" fill="none" stroke-width="4"/>
  </g>
</g>
</svg>'''
svg = head + bank(1,left,[1,4,7,3],.24) + panel + bank(2,right,[2,5,8,6],.67) + footer
svg = svg.replace('>POWERSHELL</text>', ' textLength="64" lengthAdjust="spacingAndGlyphs">POWERSHELL</text>')

# Give reduced-motion visitors an independent asset even when the image
# renderer does not propagate the page's media preferences into the SVG.
frozen = re.sub(r'<animate .*?</animate>', '', svg, flags=re.S)
frozen = re.sub(r'@keyframes power.*?</style>', """
.feed,.lamp,.flyback,.roll,.moving,.route-pulse{display:none}
.start,.still{display:inline}
</style>""", frozen, flags=re.S)

for suffix, drawing in [("", svg), ("-still", frozen)]:
    wall = ET.fromstring(drawing)
    panels = wall.findall("{http://www.w3.org/2000/svg}svg")
    if len(panels) != 3 or any(p.get("height") != str(height) or p.get("y") != str(top) for p in panels):
        raise ValueError("The three mobile panels must be aligned")
    (assets / f"agt-6000-mobile{suffix}.svg").write_bytes(drawing.encode("utf-8"))
