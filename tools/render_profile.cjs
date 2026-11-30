// Render GitHub-native disclosure keys and their readouts from the same console
// and snapshot as Pages. GitHub's image proxy can display self-contained SVG.
const fs = require("node:fs/promises");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright-core");

const site = "https://gitosaurusrex.github.io/gitosaurusrex/";
const output = path.resolve(process.argv[2] || "_site");
const assets = path.join(output, "profile", "v2");
const xml = text => String(text).replaceAll("&", "&amp;").replaceAll('"', "&quot;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");

async function renderWall(page) {
  const wall = page.locator(".wall");
  const geometry = await wall.evaluate(w => {
    const outer = w.getBoundingClientRect();
    function frame(e) {
      const r=e.getBoundingClientRect();
      return {x:r.x-outer.x,y:r.y-outer.y,width:r.width,height:r.height};
    }
    const screens = [...w.querySelectorAll(".crt")].map((e,i)=>({
      ...frame(e), graphic:e.querySelector("svg").innerHTML,label:frame(e.parentElement.querySelector(".id")),
      tone:channels[i][2], ink:channels[i][3], view:e.closest("button").dataset.view,
      fixed:[1,5,6].includes(i)
    }));
    const panel=w.querySelector(".panel-face");
    return {width:outer.width,height:outer.height,screens,panel:{...frame(panel),graphic:panel.innerHTML,photo:w.querySelector(".hal img").src}};
  });
  const frame = r => 'x="'+r.x+'" y="'+r.y+'" width="'+r.width+'" height="'+r.height+'"';
  const displays = geometry.screens.map((s,i)=>{
    const role = s.fixed ? "fixed" : s.view;
    return '<text x="'+s.label.x+'" y="'+(s.label.y+9)+'" font-size="9" font-weight="bold" letter-spacing="2" fill="#e6eae9">C '+(i+1)+'</text><svg '+frame(s)+' viewBox="0 0 180 180" class="'+role+' channel-'+i+'" style="--tone:'+s.tone+';color:'+s.ink+';--duration:'+(15+i)+'s">'+
      '<rect x="1" y="1" width="178" height="178" rx="11" fill="'+s.tone+'"/>'+s.graphic+
      '<rect x="1" y="1" width="178" height="178" rx="11" fill="url(#scan)"/></svg>';
  });
  const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+geometry.width+' '+geometry.height+'">'+
    '<title>AGT 6000 telemetry wall</title><defs><pattern id="scan" width="3" height="3" patternUnits="userSpaceOnUse"><path d="M0 0h3" stroke="#000" opacity=".09"/></pattern></defs>'+
    '<style>text{font-family:Arial,sans-serif}.code text,.diagram text{fill:currentColor;letter-spacing:1px}.fixed>.code{opacity:0}'+
    'svg.code>g.code,svg.diagram>g.diagram{animation:lit var(--duration) infinite}svg.code>g.diagram,svg.diagram>g.code{animation:unlit var(--duration) infinite}'+
    '@keyframes lit{0%,44%,100%{opacity:1}50%,94%{opacity:0}}@keyframes unlit{0%,44%,100%{opacity:0}50%,94%{opacity:1}}'+
    '.scope-traces{animation:scope 8s ease-in-out infinite alternate}@keyframes scope{from{transform:translateX(-5px)}to{transform:translateX(5px)}}'+
    '.route-pulse{offset-path:path("M31 49V113H148Q152 113 152 109V85Q152 81 148 81H31V145");animation:packet 10s linear infinite}@keyframes packet{to{offset-distance:100%}}'+
    '.channel-1 .diagram rect:not(:first-child){transform-box:fill-box;transform-origin:left;animation:meter 8s infinite}@keyframes meter{0%{transform:scaleX(.02)}12%,100%{transform:scaleX(1)}}'+
    '.channel-6 polyline{stroke-dasharray:600;animation:draw 8s infinite}@keyframes draw{0%{stroke-dashoffset:600}25%,100%{stroke-dashoffset:0}}'+
    '@media(prefers-reduced-motion:reduce){*{animation:none!important}svg.code>g.diagram,svg.diagram>g.code{opacity:0}}</style>'+
    '<rect width="100%" height="100%" fill="#000"/>'+
    displays.join("")+'<svg '+frame(geometry.panel)+' viewBox="0 0 330 990" overflow="hidden"><image x="-25" y="-31" width="385" height="1057" href="'+geometry.panel.photo+'"/>'+geometry.panel.graphic+'</svg></svg>';
  await fs.writeFile(path.join(assets,"wall.svg"),svg);
  await fs.writeFile(path.join(assets,"wall-still.svg"),svg.replace("</style>",'*{animation:none!important}svg.code>g.diagram,svg.diagram>g.code{opacity:0}</style>'));
}

// Measure the console's own line breaks in Chromium. Emit native SVG text
// instead of flattening the title, paragraph and stack into a screenshot.
async function panelSvg(page, record, font) {
  const drawing = await page.locator(".surround").evaluate(panel=>{
    const area=panel.getBoundingClientRect(), shapes=[], lines=[];
    const canvas=document.createElement("canvas").getContext("2d");
    function rect(r){return {x:r.x-area.x,y:r.y-area.y,w:r.width,h:r.height}}
    for(const el of panel.querySelectorAll(".languagebar,.languagebar i,.legend i,.weekly>div")){
      const r=rect(el.getBoundingClientRect()),style=getComputedStyle(el);
      const divider=el.matches(".weekly>div");
      shapes.push({...r,h:divider?1:r.h,color:divider?style.borderTopColor:style.backgroundColor,bar:el.matches(".languagebar i")});
    }
    const walker=document.createTreeWalker(panel,NodeFilter.SHOW_TEXT);
    while(walker.nextNode()){
      const text=walker.currentNode,parent=text.parentElement;
      if(!parent.getClientRects().length||parent.closest(".actions"))continue;
      const style=getComputedStyle(parent);
      const family=style.fontFamily,size=parseFloat(style.fontSize),weight=style.fontWeight;
      canvas.font=weight+" "+size+"px "+family;
      const metrics=canvas.measureText("Hg");
      // The range box covers the font ascent and descent, unlike the line box.
      let line=null,lastTop=-1;
      for(const match of text.textContent.matchAll(/\S+\s*/gu)){
        const range=new Range();range.setStart(text,match.index);range.setEnd(text,match.index+match[0].trimEnd().length);
        const box=rect(range.getBoundingClientRect());
        if(!box.w)continue;
        if(!line||Math.abs(box.y-lastTop)>1){
          line={x:box.x,y:box.y+(metrics.fontBoundingBoxAscent||size*.85),text:"",size,weight,family,color:style.color,spacing:style.letterSpacing};
          lines.push(line);lastTop=box.y;
        }
        line.text+=style.textTransform==="uppercase"?match[0].toUpperCase():match[0];
      }
    }
    return {w:area.width,h:area.height,shapes,lines};
  });
  const {w,h}=drawing;
  const title=record.id==="bio"?"@gitosaurusrex":record.label.toUpperCase();
  const shapes=drawing.shapes.map(s=>'<rect x="'+s.x+'" y="'+s.y+'" width="'+s.w+'" height="'+s.h+'" fill="'+s.color+'" class="'+(s.bar?"meter":"rule")+'"/>').join("");
  const text=drawing.lines.map(l=>'<text x="'+l.x.toFixed(2)+'" y="'+l.y.toFixed(2)+'" font-family="'+xml(l.family)+'" font-size="'+l.size+'" font-weight="'+l.weight+'" letter-spacing="'+l.spacing+'" fill="'+l.color+'">'+xml(l.text.trimEnd())+'</text>').join("");
  return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'"><title>'+xml(title)+'</title><metadata>'+xml(font.license)+'</metadata>'+
    '<style>'+font.css+'.sweep{animation:scan 8s linear infinite}.meter{transform-box:fill-box;transform-origin:left;animation:load .9s ease-out both}.cursor{animation:blink 1.7s steps(1) infinite}@keyframes load{from{transform:scaleX(.01)}}@keyframes scan{0%{transform:translateY(-20px)}65%,100%{transform:translateY('+h+'px)}}@keyframes blink{60%{opacity:.12}}@media(prefers-reduced-motion:reduce){*{animation:none!important}.sweep{opacity:0}}</style>'+
    '<defs><linearGradient id="frame" x2="1" y2="1"><stop stop-color="#acb7b6"/><stop offset=".46" stop-color="#293335"/><stop offset="1" stop-color="#879390"/></linearGradient><linearGradient id="beam" x2="0" y2="1"><stop stop-color="#aadcec" stop-opacity="0"/><stop offset=".83" stop-color="#aadcec" stop-opacity=".045"/><stop offset="1" stop-color="#aadcec" stop-opacity="0"/></linearGradient><clipPath id="screen"><rect x="6" y="6" width="'+(w-12)+'" height="'+(h-12)+'"/></clipPath></defs>'+
    '<rect width="100%" height="100%" fill="url(#frame)"/><rect x="4" y="4" width="'+(w-8)+'" height="'+(h-8)+'" fill="#020303" stroke="#171c1c" stroke-width="3"/>'+
    '<g clip-path="url(#screen)">'+shapes+text+'<rect class="sweep" x="5" y="0" width="'+(w-10)+'" height="19" fill="url(#beam)"/><rect class="cursor" x="'+(w-18)+'" y="'+(h-15)+'" width="6" height="3" fill="#b9d4d6"/></g></svg>';
}

function keySvg(record) {
  const project=record.number!==undefined, width=148,height=56;
  const shades=project?(record.private?["#eeecdf","#d4d1c2","#aaa895"]:["#fff1d4","#e7d7b7","#b9a586"]):["#b9e4df","#83b9c0","#527c85"];
  const words=record.label.toUpperCase().split(" "),lines=[""];
  for(const word of words){const i=lines.length-1,newLine=(lines[i]+" "+word).trim();if(lines[i]&&newLine.length>15)lines.push(word);else lines[i]=newLine}
  const label=lines.map((line,i)=>'<text x="74" y="'+(32-(lines.length-1)*6+i*12)+'" text-anchor="middle" font-size="11.5" font-weight="700">'+xml(line)+'</text>').join("");
  const mark=project?'<text x="8" y="12" font-size="8">'+record.number+'</text><rect x="135" y="44" width="5" height="5" fill="'+(record.private?"#302e28":"none")+'" stroke="#302e28"/>':"";
  return '<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+height+'" viewBox="0 0 148 56"><title>'+xml(record.accessible)+'</title><defs><linearGradient id="cap" x2="0" y2="1"><stop stop-color="'+shades[0]+'"/><stop offset=".15" stop-color="'+shades[1]+'"/><stop offset=".85" stop-color="'+shades[1]+'"/><stop offset="1" stop-color="'+shades[2]+'"/></linearGradient></defs><rect width="148" height="56" rx="2" fill="#1a2022"/><rect x="3" y="3" width="142" height="49" rx="1" fill="url(#cap)"/><g fill="#232624" font-family="Arial,sans-serif">'+mark+label+'</g></svg>';
}

const base=site+"profile/v2/";
const target=id=>"agt-"+id;
const picture=r=>'<picture><source media="(max-width: 600px)" srcset="'+base+r.id+'-small.svg"><img src="'+base+r.id+'.svg" width="100%" alt="'+xml(r.alt)+'"></picture>';
function bank(items){
  return '<p>'+items.map(r=>'<a href="#user-content-'+target(r.id)+'" title="'+xml(r.accessible)+'"><img src="'+base+r.id+'-key.svg" width="109" alt="'+xml(r.accessible)+'"></a>').join(" ")+'</p>';
}
function makeReadme(records) {
  const [bio,...rest]=records;
  const controls=records.filter(r=>r.number===undefined),projects=records.filter(r=>r.number!==undefined);
  const lines=['<picture><source media="(prefers-reduced-motion: reduce)" srcset="'+base+'wall-still.svg"><img src="'+base+'wall.svg" width="100%" alt="AGT 6000: eight animated telemetry screens and a green oscilloscope"></picture>',"",
    '<details open name="agt-mode"><summary><strong>INFORMATION READOUT</strong></summary>','<a id="'+target("bio")+'"></a>',"",picture(bio),"","</details>","",
    bank(controls),"","**PROJECT REGISTRY**","",bank(projects.slice(0,7)),bank(projects.slice(7)),"",
    '<details name="agt-mode"><summary><strong>RECORD ACCESS</strong></summary>',""];
  for(const [label,group] of [["Display control",rest.filter(r=>!r.number)],["Channels 01–07",projects.slice(0,7)],["Channels 08–14",projects.slice(7)]]){
    lines.push('<details name="agt-bank"><summary>'+label+'</summary>',"");
    for(const r of group){
      lines.push('<details name="agt-record"><summary>'+xml(r.accessible)+'</summary>','<a id="'+target(r.id)+'"></a>',"",picture(r),"");
      const links=r.links.map(([name,href])=>'['+name+']('+href+')');
      links.push('[Return to controls](#user-content-'+target("bio")+')');
      lines.push(links.join(" · "),"","</details>","");
    }
    lines.push("</details>","");
  }
  lines.push("</details>","","**[Open the interactive AGT 6000 console ↗]("+site+")**","");
  return lines.join("\n");
}
async function main() {
  await fs.mkdir(assets,{recursive:true});
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||"/usr/bin/google-chrome",headless:true});
  try{
    const page=await browser.newPage({viewport:{width:1320,height:930}});
    await page.emulateMedia({reducedMotion:"reduce"});
    await page.goto(pathToFileURL(path.join(output,"index.html")).href);
    await page.evaluate(async()=>{await document.fonts.ready;await document.querySelector(".hal img").decode()});
    await renderWall(page);
    const {records,font}=await page.evaluate(()=>{
      const records=[["bio","Owner profile"],["career","Career history"],["mix","Language mix"],["commits","Commits / week"],["workflow","Agent workflow"]].map(([id,label])=>({id,label,accessible:label}));
      projects.forEach((p,i)=>records.push({id:"p"+i,label:p[0],number:pad(i+1),private:i>=7,accessible:pad(i+1)+" · "+p[0]+" · "+(i>=7?"private":"public")+" project"}));
      for(const r of records){
        select(r.id,false,true);
        r.links=[...document.querySelectorAll("#readout .actions a")].map(a=>[a.textContent,a.href]);
        r.alt=["mix","commits"].includes(r.id)?r.label+" · nightly telemetry":document.querySelector("#readout h1").innerText+". "+[...document.querySelectorAll("#readout p,#readout .stack,#readout li")].map(e=>e.innerText.replace(/^STACK/,"Stack: ").replace(/^(\d\d)(?=\S)/,"$1 ")).join(" ");
      }
      const face=[...document.styleSheets[0].cssRules].find(r=>r.type===CSSRule.FONT_FACE_RULE);
      return {records,font:{css:face.cssText,license:document.getElementById("orbitron-license").textContent}};
    });
    await page.addStyleTag({content:'.actions,.wall,.control-panel,.catalog{display:none!important}.instrument,.desk,.middle{display:block;width:100%;max-width:none;margin:0;padding:0;border:0}.surround{width:100%}.readout{height:auto;min-height:0}.readout h1{margin-top:14px}.weekly{margin-bottom:7px}'});
    for(const [width,suffix] of [[820,""],[355,"-small"]]){
      await page.setViewportSize({width,height:900});
      for(const r of records){
        await page.evaluate(id=>select(id,false,true),r.id);
        await fs.writeFile(path.join(assets,r.id+suffix+".svg"),await panelSvg(page,r,font));
        if(!suffix)await fs.writeFile(path.join(assets,r.id+"-key.svg"),keySvg(r));
      }
    }
    if(process.argv[3])await fs.writeFile(process.argv[3],makeReadme(records));
  }finally{await browser.close()}
}
main().catch(error=>{console.error(error);process.exitCode=1});
