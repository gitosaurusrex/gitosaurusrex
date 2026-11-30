// Render GitHub-native disclosure keys and their readouts from the same console
// and snapshot as Pages. GitHub's image proxy can display self-contained SVG.
const fs = require("node:fs/promises");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright-core");

const site = "https://gitosaurusrex.github.io/gitosaurusrex/";
const output = path.resolve(process.argv[2] || "_site");
const assets = path.join(output, "profile");
const xml = text => String(text).replaceAll("&", "&amp;").replaceAll('"', "&quot;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");

async function renderWall(page) {
  const wall = page.locator(".wall");
  const background = await wall.screenshot({path:path.join(assets,"wall.png")});
  const geometry = await wall.evaluate(w => {
    const outer = w.getBoundingClientRect();
    function frame(e) {
      const r=e.getBoundingClientRect();
      return {x:r.x-outer.x,y:r.y-outer.y,width:r.width,height:r.height};
    }
    const screens = [...w.querySelectorAll(".crt")].map((e,i)=>({
      ...frame(e), graphic:e.querySelector("svg").innerHTML,
      tone:channels[i][2], ink:channels[i][3], view:e.closest("button").dataset.view,
      fixed:[1,5,6].includes(i)
    }));
    const panel=w.querySelector(".panel-face");
    return {width:outer.width,height:outer.height,screens,panel:{...frame(panel),graphic:panel.innerHTML}};
  });
  const frame = r => 'x="'+r.x+'" y="'+r.y+'" width="'+r.width+'" height="'+r.height+'"';
  const displays = geometry.screens.map((s,i)=>{
    const role = s.fixed ? "fixed" : s.view;
    return '<svg '+frame(s)+' viewBox="0 0 180 180" class="'+role+'" style="--tone:'+s.tone+';color:'+s.ink+';--duration:'+(15+i)+'s">'+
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
    '@media(prefers-reduced-motion:reduce){*{animation:none!important}svg.code>g.diagram,svg.diagram>g.code{opacity:0}}</style>'+
    '<image width="100%" height="100%" href="data:image/png;base64,'+background.toString("base64")+'"/>'+
    displays.join("")+'<svg '+frame(geometry.panel)+' viewBox="0 0 330 990">'+geometry.panel.graphic+'</svg></svg>';
  await fs.writeFile(path.join(assets,"wall.svg"),svg);
}

function keycap(record) {
  const project = record.number !== undefined;
  const fill = project ? (record.private ? ["#eee9d9","#d4d1c2","#aaa895"] : ["#fff1d4","#e7d7b7","#b9a586"]) : ["#b9e4df","#83b9c0","#527c85"];
  const number=project?'<text x="11" y="12" font-size="9">'+record.number+'</text>':"";
  const mark=project?'<rect x="292" y="21" width="6" height="6" fill="'+(record.private?"#302e28":"none")+'" stroke="#302e28"/>':"";
  return '<svg xmlns="http://www.w3.org/2000/svg" width="310" height="34" viewBox="0 0 310 34"><defs><linearGradient id="cap" x2="0" y2="1">'+
    '<stop stop-color="'+fill[0]+'"/><stop offset=".18" stop-color="'+fill[1]+'"/><stop offset=".86" stop-color="'+fill[1]+'"/><stop offset="1" stop-color="'+fill[2]+'"/></linearGradient></defs>'+
    '<rect width="310" height="34" rx="2" fill="#24292a"/><rect x="3" y="3" width="304" height="27" rx="1" fill="url(#cap)"/>'+
    '<g fill="#202423" font-family="Arial,sans-serif">'+number+'<text x="155" y="21" text-anchor="middle" font-size="12" font-weight="700" letter-spacing="1">'+xml(record.label.toUpperCase())+'</text></g>'+mark+'</svg>';
}

function disclosure(record) {
  const url=site+"profile/"+record.id;
  const section='<details name="agt-readout"'+(record.id==="bio"?" open":"")+'>';
  const summary='<summary><picture><img src="'+url+'-key.svg" width="310" alt="'+xml(record.accessible)+'"></picture></summary>';
  const panel='<picture><source media="(max-width: 600px)" srcset="'+url+'-small.png"><img src="'+url+'.png" width="100%" alt="'+xml(record.alt)+'"></picture>';
  const links=record.links.map(([label,href])=>'['+label+']('+href+')').join(" · ");
  return [section,summary,"",panel,"",...(links?[links,""]:[]),"</details>",""].join("\n");
}

async function main() {
  await fs.mkdir(assets,{recursive:true});
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||"/usr/bin/google-chrome",headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1320,height:930},deviceScaleFactor:1});
    await page.emulateMedia({reducedMotion:"reduce"});
    await page.goto(pathToFileURL(path.join(output,"index.html")).href);
    await page.evaluate(async()=>{await document.fonts.ready;await document.querySelector(".hal img").decode()});
    await renderWall(page);
    const records=await page.evaluate(()=>{
      const items=[["bio","Owner profile"],["career","Career history"],["mix","Language mix"],["commits","Commits / week"],["workflow","Agent workflow"]]
        .map(([id,label])=>({id,label,accessible:label}));
      projects.forEach((p,i)=>items.push({id:"p"+i,label:p[0],number:pad(i+1),private:i>=7,accessible:pad(i+1)+" · "+p[0]+" · "+(i>=7?"private":"public")+" project"}));
      for(const r of items){
        select(r.id,false,true);
        r.links=[...document.querySelectorAll("#readout .actions a")].map(a=>[a.textContent,a.href]);
        if(r.id==="mix"||r.id==="commits")r.alt=r.label+" from the latest nightly snapshot.";
        else {
          const blocks=document.querySelectorAll("#readout h1,#readout p,#readout .stack,#readout .trajectory li");
          r.alt=[...blocks].map(e=>e.innerText.replace(/^STACK/,"Stack · ").replace(/^(\d\d)(?=\S)/,"$1 ")).join(" ");
        }
      }
      return items;
    });
    await page.addStyleTag({content:'.actions,.wall,.control-panel,.catalog{display:none!important}.instrument,.desk,.middle{display:block;width:100%;max-width:none;margin:0;padding:0;border:0}.surround{width:100%}.readout{height:auto;min-height:0}.readout h1{margin-top:14px}.weekly{margin-bottom:7px}'});
    for(const [width,suffix] of [[820,""],[355,"-small"]]){
      await page.setViewportSize({width,height:900});
      for(const record of records){
        await page.evaluate(id=>select(id,false,true),record.id);
        await page.locator(".surround").screenshot({path:path.join(assets,record.id+suffix+".png")});
        if(!suffix)await fs.writeFile(path.join(assets,record.id+"-key.svg"),keycap(record));
      }
    }
    if(process.argv[3]){
      const lines=['<picture><source media="(prefers-reduced-motion: reduce)" srcset="'+site+'profile/wall.png"><img src="'+site+'profile/wall.svg" width="100%" alt="AGT 6000 · eight telemetry displays surrounding the green oscilloscope"></picture>',""];
      for(const r of records){if(r.id==="p0")lines.push("### Project registry","");lines.push(disclosure(r))}
      lines.push("**[Open the interactive AGT 6000 console ↗]("+site+")**","");
      await fs.writeFile(process.argv[3],lines.join("\n"));
    }
  } finally {await browser.close()}
}
main().catch(error=>{console.error(error);process.exitCode=1});
