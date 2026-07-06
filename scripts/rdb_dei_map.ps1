<#
.SYNOPSIS
  DEI中心・同心円ゾーン型の研究者ネットワークマップ(自己完結HTML)を生成する。DD-034-1。
.DESCRIPTION
  中心＝DEIコア(人の多様性)、中間＝接続領域(社会)、外周＝周辺ポテンシャル(自然・環境)。
  中心からの距離＝DEIコアへの近さ。ノード=精読81名、エッジ=実結合(共著/科研費)＋概念結合(トグル)。
  出力: doc/DD/DD-034/dei-centered-map.html
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/rdb_dei_map.ps1
#>
[CmdletBinding()]
param([double]$CosMin=0.92,[int]$TopK=3,[string]$ClsFile='classification-reviewed.json')
$ErrorActionPreference='Stop'
$RepoRoot=Split-Path -Parent $PSScriptRoot
$OutDir=Join-Path $RepoRoot 'outputs/rdb'
$cls=Get-Content -Raw -Encoding UTF8 (Join-Path $OutDir $ClsFile)|ConvertFrom-Json
$res=Get-Content -Raw -Encoding UTF8 (Join-Path $OutDir 'researchers.json')|ConvertFrom-Json
$resById=@{}; foreach($r in $res){ $resById[$r.systemId]=$r }
$ds=@($cls|Where-Object{$_.isDs})
Write-Host ("DSノード: {0}" -f $ds.Count) -ForegroundColor Cyan

# 実結合(共著/科研費): 氏名照合 or 同一論文/科研費の共有
function Blob($id){ $r=$resById[$id]; (@($r.sections.papers)+@($r.sections.grants)) -join ' ' }
function WorkKeys($id){ $r=$resById[$id]; $ks=New-Object System.Collections.Generic.HashSet[string]
  foreach($g in @($r.sections.grants)){ $t=($g -replace '\s',''); if($t.Length -ge 12){[void]$ks.Add('G:'+$t.Substring(0,[Math]::Min(22,$t.Length)))}; foreach($m in [regex]::Matches($g,'課題番号[ID：:]*\s*([0-9A-Za-z]{6,})')){[void]$ks.Add('K:'+$m.Groups[1].Value)} }
  foreach($p in @($r.sections.papers)){ $t=($p -replace '\s',''); if($t.Length -ge 16){[void]$ks.Add('P:'+$t.Substring(0,[Math]::Min(26,$t.Length)))} }
  return ,$ks }
$blob=@{}; $gk=@{}; foreach($n in $ds){ $blob[$n.systemId]=Blob $n.systemId; $gk[$n.systemId]=WorkKeys $n.systemId }
$actual=New-Object System.Collections.Generic.List[object]
for($i=0;$i -lt $ds.Count;$i++){ for($j=$i+1;$j -lt $ds.Count;$j++){
  $a=$ds[$i];$b=$ds[$j];$an=$a.name;$bn=$b.name;$ans=$an -replace ' ','';$bns=$bn -replace ' ',''
  $nh=($blob[$a.systemId] -match [regex]::Escape($bn)) -or ($blob[$a.systemId] -match [regex]::Escape($bns)) -or ($blob[$b.systemId] -match [regex]::Escape($an)) -or ($blob[$b.systemId] -match [regex]::Escape($ans))
  $gh=$false; foreach($k in $gk[$a.systemId]){ if($gk[$b.systemId].Contains($k)){$gh=$true;break} }
  if($nh -or $gh){ $actual.Add(@{s=$i;t=$j}) }
}}
# 概念結合: コサイン類似
function Cos($x,$y){ $d=0;$nx=0;$ny=0; for($k=0;$k -lt 8;$k++){$d+=$x[$k]*$y[$k];$nx+=$x[$k]*$x[$k];$ny+=$y[$k]*$y[$k]}; if($nx*$ny -eq 0){return 0}; return $d/([math]::Sqrt($nx)*[math]::Sqrt($ny)) }
$cand=@{}
for($i=0;$i -lt $ds.Count;$i++){ for($j=$i+1;$j -lt $ds.Count;$j++){
  $shared=@($ds[$i].layers|Where-Object{$ds[$j].layers -contains $_}).Count; if($shared -lt 1){continue}
  $c=Cos $ds[$i].vec $ds[$j].vec
  if($c -ge $CosMin){ if(-not $cand.ContainsKey($i)){$cand[$i]=@()}; if(-not $cand.ContainsKey($j)){$cand[$j]=@()}; $cand[$i]+=@{o=$j;c=$c}; $cand[$j]+=@{o=$i;c=$c} }
}}
$cset=@{}
foreach($i in $cand.Keys){ foreach($e in ($cand[$i]|Sort-Object{ -$_.c }|Select-Object -First $TopK)){ $k=([math]::Min($i,$e.o)).ToString()+'-'+([math]::Max($i,$e.o)).ToString(); if(-not $cset.ContainsKey($k)){$cset[$k]=@{s=[math]::Min($i,$e.o);t=[math]::Max($i,$e.o);w=$e.c}} } }
$concept=@($cset.Values)
Write-Host ("実結合 {0} / 概念結合 {1}" -f $actual.Count,$concept.Count)

# ゾーン: 人=core(中心), 社会=mid(接続), 自然=periph(周辺)
$zmap=@{'人'='core';'社会'='mid';'自然'='periph'}
$nodeJs=@(); for($i=0;$i -lt $ds.Count;$i++){ $n=$ds[$i]
  $nm=$n.name -replace "'","’"; $af=(($n.affiliation -split ' / ')[0]) -replace "'","’"
  $z=$zmap[$n.primaryLayer]; if(-not $z){$z='periph'}
  $nodeJs+=("{{id:{0},name:'{1}',z:'{2}',s:{3},tri:{4},lay:'{5}',aff:'{6}'}}" -f $i,$nm,$z,$n.dsScore,($n.layerScore -eq 3).ToString().ToLower(),($n.layers -join '・'),$af)
}
$edgeJs=@()
foreach($e in $actual){ $edgeJs+=("{{s:{0},t:{1},type:'a'}}" -f $e.s,$e.t) }
foreach($e in $concept){ $w=([double]$e.w).ToString('0.00',[Globalization.CultureInfo]::InvariantCulture); $edgeJs+=("{{s:{0},t:{1},type:'c',w:{2}}}" -f $e.s,$e.t,$w) }
$layerCounts=($ds|Group-Object primaryLayer|ForEach-Object{ "$($_.Name):$($_.Count)" }) -join ' / '
$dataJs="const NODES=["+($nodeJs -join ',')+"];`nconst EDGES=["+($edgeJs -join ',')+"];`nconst STATS={total:$($cls.Count),ds:$($ds.Count),act:$($actual.Count),con:$($concept.Count)};"

$head=@'
<!DOCTYPE html><html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ダイバーシティ科学 DEI中心マップ｜DD-034</title>
<style>
:root{--ink:#1a2233;--sub:#5b6675;--line:#e2e6ee;--bg:#f7f9fc}*{box-sizing:border-box}
body{margin:0;font-family:"Segoe UI","Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;color:var(--ink);background:var(--bg)}
header{padding:16px 22px 12px;border-bottom:1px solid var(--line);background:#fff}
h1{font-size:18px;margin:0 0 4px}.def{font-size:12.5px;color:var(--sub);max-width:960px;line-height:1.6}.def b{color:var(--ink)}
.note{font-size:11.5px;color:var(--sub);margin-top:6px}.wrap{display:flex;flex-wrap:wrap}.graph{flex:1 1 680px;min-width:320px}
svg{width:100%;height:80vh;min-height:540px;display:block}aside{width:238px;padding:16px 18px;border-left:1px solid var(--line);background:#fff;font-size:12px}
aside h2{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--sub);margin:0 0 8px}
.leg{display:flex;align-items:flex-start;gap:8px;margin:6px 0}.dot{width:13px;height:13px;border-radius:50%;flex:none;margin-top:2px}
.leg b{font-weight:700}.leg small{color:var(--sub)}
.edge-c{stroke:#9fb0c8}.edge-a{stroke:#e8663d}
.lbl{font-size:9px;fill:var(--ink);paint-order:stroke;stroke:#fff;stroke-width:2.4px;stroke-linejoin:round;pointer-events:none}
.zlabel{font-size:12px;font-weight:800;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round;pointer-events:none;letter-spacing:.04em}
circle.node{cursor:grab;stroke:#fff;stroke-width:1.3px}circle.tri{stroke:#f5b300;stroke-width:2.6px}
#tip{position:fixed;pointer-events:none;background:#1a2233;color:#fff;font-size:11.5px;padding:6px 9px;border-radius:6px;opacity:0;transition:opacity .1s;max-width:230px;line-height:1.5;z-index:9}
.foot{padding:8px 22px 16px;font-size:11px;color:var(--sub);border-top:1px solid var(--line);background:#fff}
.big{font-size:20px;font-weight:700;color:var(--ink)}
</style></head><body>
<header>
<h1>ダイバーシティ科学 ― DEI中心マップ <span style="font-weight:400;color:#5b6675;font-size:13px">DD-034 / 埼玉大RDB</span></h1>
<div class="def"><b>DEIコア</b>（ジェンダー・障がい・多文化・マイノリティ・包摂・公正）を<b>中心</b>に置き、社会・制度は<b>接続領域</b>、自然・環境・技術教育は<b>周辺ポテンシャル</b>として、<b>中心からの距離＝DEIコアへの近さ</b>で読む地図。周辺をDEI中心課題へどう結び付けるかを検討するための土台。</div>
<div class="note">※ 全434名を辞書一次抽出＋LLM精読で81名に精査。ノードをドラッグ／カーソルで直接の共同研究者を強調できます。</div>
</header>
<div class="wrap"><div class="graph"><svg id="svg" viewBox="0 0 1360 940" preserveAspectRatio="xMidYMid meet"></svg></div>
<aside>
<h2>母集団</h2>
<div><span class="big" id="stDs"></span> / <span id="stTot"></span> 名がDS該当</div>
<h2 style="margin-top:14px">ゾーン（中心からの距離）</h2>
<div class="leg"><span class="dot" style="background:#e0574f"></span><span><b>中心研究</b><br><small>人の多様性＝DEIコア</small></span></div>
<div class="leg"><span class="dot" style="background:#3f7fd6"></span><span><b>接続領域</b><br><small>社会の多様性・制度・政策</small></span></div>
<div class="leg"><span class="dot" style="background:#4a9e4e"></span><span><b>周辺ポテンシャル</b><br><small>自然・環境・技術教育</small></span></div>
<div class="leg"><span class="dot" style="background:#fff;border:2.6px solid #f5b300"></span><span>三層横断（学際）</span></div>
<h2 style="margin-top:14px">エッジ</h2>
<div class="leg"><span style="display:inline-block;width:24px;height:0;border-top:3px solid #e8663d;flex:none;margin-top:8px"></span>実結合：共著・科研費</div>
<div class="leg"><span style="display:inline-block;width:24px;height:0;border-top:2px dashed #9fb0c8;flex:none;margin-top:8px"></span>概念結合：関係軸が近い</div>
<label style="display:flex;align-items:center;gap:7px;margin:8px 0 0;cursor:pointer;font-size:12px;color:#1a2233"><input type="checkbox" id="toggleConcept"> 概念結合を重ねて表示</label>
<h2 style="margin-top:14px">サイズ</h2><div style="color:#5b6675">DS該当度に比例</div>
</aside></div>
<div class="foot" id="foot"></div><div id="tip"></div>
'@

$js=@'
<script>
const ZCOL={core:'#e0574f',mid:'#3f7fd6',periph:'#4a9e4e'};
const ZLABEL={core:'中心研究',mid:'接続領域',periph:'周辺ポテンシャル'};
const W=1360,H=940,CX=W*0.44,CY=H*0.5,svg=document.getElementById('svg'),NS='http://www.w3.org/2000/svg';
const RT={core:150,mid:320,periph:485};
document.getElementById('stDs').textContent=STATS.ds;document.getElementById('stTot').textContent=STATS.total;
document.getElementById('foot').textContent='中心＝DEIコア（人の多様性）、青＝接続領域（社会）、緑＝周辺ポテンシャル（自然・環境）。中心からの距離がDEIコアへの近さ。実線＝実結合 '+STATS.act+' 本（共著・科研費）。右のチェックで概念結合 '+STATS.con+' 本を重ねられます。';
const rad=n=>4.5+n.s/10;
const actualE=EDGES.filter(e=>e.type==='a'),conceptE=EDGES.filter(e=>e.type==='c');
NODES.forEach(n=>{n.adj=new Set();});
actualE.forEach(e=>{NODES[e.s].adj.add(e.t);NODES[e.t].adj.add(e.s);});
const zc={core:0,mid:0,periph:0}; NODES.forEach(n=>{n.zi=zc[n.z]++;});
const zoff={core:0.3,mid:0.9,periph:1.7};
NODES.forEach(n=>{const cnt=zc[n.z]||1;const a=(n.zi/cnt)*6.283+zoff[n.z];n.rt=Math.max(70,RT[n.z]-(n.s-45)*0.7);n.x=CX+Math.cos(a)*n.rt;n.y=CY+Math.sin(a)*n.rt;n.vx=0;n.vy=0;});
svg.innerHTML='<g id="gg"></g><g id="gc"></g><g id="ge"></g><g id="gn"></g>';
const gg=svg.querySelector('#gg'),gc=svg.querySelector('#gc'),ge=svg.querySelector('#ge'),gn=svg.querySelector('#gn');
[238,405,560].forEach(r=>{const c=document.createElementNS(NS,'circle');c.setAttribute('cx',CX);c.setAttribute('cy',CY);c.setAttribute('r',r);c.setAttribute('fill','none');c.setAttribute('stroke','#d3ddd0');c.setAttribute('stroke-dasharray','3 6');gg.appendChild(c);});
[['core',150],['mid',322],['periph',488]].forEach(zr=>{const t=document.createElementNS(NS,'text');t.setAttribute('x',CX+zr[1]);t.setAttribute('y',CY-9);t.setAttribute('text-anchor','middle');t.setAttribute('class','zlabel');t.setAttribute('fill',ZCOL[zr[0]]);t.textContent=ZLABEL[zr[0]];gg.appendChild(t);});
gc.style.display='none';
conceptE.forEach(e=>{const l=document.createElementNS(NS,'line');l.setAttribute('class','edge-c');l.setAttribute('stroke-dasharray','4 3');l.setAttribute('stroke-width',Math.max(.6,(e.w-0.88)*6));l.setAttribute('opacity',0.5);e._el=l;gc.appendChild(l);});
actualE.forEach(e=>{const l=document.createElementNS(NS,'line');l.setAttribute('class','edge-a');l.setAttribute('stroke-width',2.2);l.setAttribute('opacity',0.85);e._el=l;ge.appendChild(l);});
NODES.forEach(n=>{const c=document.createElementNS(NS,'circle');c.setAttribute('class','node'+(n.tri?' tri':''));c.setAttribute('r',rad(n));c.setAttribute('fill',ZCOL[n.z]);n._el=c;gn.appendChild(c);
 const t=document.createElementNS(NS,'text');t.setAttribute('class','lbl');t.setAttribute('text-anchor','middle');t.textContent=n.name;n._t=t;gn.appendChild(t);
 c.addEventListener('mousedown',ev=>{drag=n;ev.preventDefault();});
 c.addEventListener('mouseenter',()=>hoverOn(n));c.addEventListener('mousemove',ev=>showTip(ev,n));c.addEventListener('mouseleave',()=>{hoverOff();hideTip();});});
function tick(){for(let i=0;i<NODES.length;i++)for(let j=i+1;j<NODES.length;j++){const a=NODES[i],b=NODES[j];let dx=a.x-b.x,dy=a.y-b.y,d2=dx*dx+dy*dy||1,d=Math.sqrt(d2);if(d>150)continue;const rep=1500/d2;const fx=dx/d*rep,fy=dy/d*rep;a.vx+=fx;a.vy+=fy;b.vx-=fx;b.vy-=fy;}
 actualE.forEach(e=>{const a=NODES[e.s],b=NODES[e.t];let dx=b.x-a.x,dy=b.y-a.y,d=Math.sqrt(dx*dx+dy*dy)||1;const k=0.02*(d-55);const fx=dx/d*k,fy=dy/d*k;a.vx+=fx;a.vy+=fy;b.vx-=fx;b.vy-=fy;});
 NODES.forEach(n=>{let dx=n.x-CX,dy=n.y-CY,r=Math.sqrt(dx*dx+dy*dy)||1;const f=0.10*(n.rt-r);n.vx+=dx/r*f;n.vy+=dy/r*f;if(n===drag)return;n.x+=n.vx*0.8;n.y+=n.vy*0.8;n.vx*=0.80;n.vy*=0.80;});}
function render(){if(gc.style.display!=='none')conceptE.forEach(e=>{const a=NODES[e.s],b=NODES[e.t];e._el.setAttribute('x1',a.x);e._el.setAttribute('y1',a.y);e._el.setAttribute('x2',b.x);e._el.setAttribute('y2',b.y);});
 actualE.forEach(e=>{const a=NODES[e.s],b=NODES[e.t];e._el.setAttribute('x1',a.x);e._el.setAttribute('y1',a.y);e._el.setAttribute('x2',b.x);e._el.setAttribute('y2',b.y);});
 NODES.forEach(n=>{n._el.setAttribute('cx',n.x);n._el.setAttribute('cy',n.y);n._t.setAttribute('x',n.x);n._t.setAttribute('y',n.y-rad(n)-3);});}
let drag=null;const tip=document.getElementById('tip');
function hoverOn(n){NODES.forEach(m=>{const on=(m===n)||n.adj.has(m.id);m._el.style.opacity=on?1:0.12;m._t.style.opacity=on?1:0.06;});actualE.forEach(e=>{e._el.style.opacity=(e.s===n.id||e.t===n.id)?1:0.05;});}
function hoverOff(){NODES.forEach(m=>{m._el.style.opacity=1;m._t.style.opacity=1;});actualE.forEach(e=>e._el.style.opacity=0.85);}
function showTip(ev,n){tip.innerHTML='<b>'+n.name+'</b><br>'+n.aff+'<br>'+ZLABEL[n.z]+'／層: '+n.lay+'<br>DS該当度: '+n.s+'／直接の共同研究者: '+n.adj.size+'名';tip.style.left=(ev.clientX+12)+'px';tip.style.top=(ev.clientY+12)+'px';tip.style.opacity=1;}
function hideTip(){tip.style.opacity=0;}
document.getElementById('toggleConcept').addEventListener('change',e=>{gc.style.display=e.target.checked?'':'none';render();});
addEventListener('mousemove',ev=>{if(!drag)return;const r=svg.getBoundingClientRect();drag.x=(ev.clientX-r.left)/r.width*W;drag.y=(ev.clientY-r.top)/r.height*H;drag.vx=drag.vy=0;});
addEventListener('mouseup',()=>drag=null);
for(let k=0;k<400;k++)tick();
function loop(){for(let k=0;k<2;k++)tick();render();requestAnimationFrame(loop);}loop();
</script></body></html>
'@

$html=$head+"`n<script>`n"+$dataJs+"`n</script>`n"+$js
$outHtml=Join-Path $RepoRoot 'doc/DD/DD-034/dei-centered-map.html'
[IO.File]::WriteAllText($outHtml,$html,(New-Object Text.UTF8Encoding($false)))
Write-Host ("出力: {0}  (層別: {1})" -f $outHtml,$layerCounts) -ForegroundColor Green
