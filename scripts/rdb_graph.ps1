<#
.SYNOPSIS
  classification-full.json の DS該当者で全体マップ(自己完結HTML)を生成する。DD-034-1 Phase4。
.DESCRIPTION
  DS該当ノード＋エッジ(実結合=共著/科研費共同、概念結合=関係軸コサイン類似)を計算し、
  依存ゼロの力学レイアウトHTML doc/DD/DD-034/full-map.html を出力。
.PARAMETER CosMin  概念結合のコサイン閾値(既定0.90)
.PARAMETER TopK    ノードあたり概念結合の最大本数(既定4)
#>
[CmdletBinding()]
param([double]$CosMin=0.92,[int]$TopK=3,[string]$ClsFile='classification-full.json')
$ErrorActionPreference='Stop'
$RepoRoot=Split-Path -Parent $PSScriptRoot
$OutDir=Join-Path $RepoRoot 'outputs/rdb'
$cls=Get-Content -Raw -Encoding UTF8 (Join-Path $OutDir $ClsFile)|ConvertFrom-Json
$res=Get-Content -Raw -Encoding UTF8 (Join-Path $OutDir 'researchers.json')|ConvertFrom-Json
$resById=@{}; foreach($r in $res){ $resById[$r.systemId]=$r }
$ds=@($cls|Where-Object{$_.isDs})
Write-Host ("DSノード: {0}" -f $ds.Count) -ForegroundColor Cyan

# 実結合: (1)相手氏名が自分の論文/科研費の著者欄に出現 (2)同一の論文タイトル/科研費(課題名先頭・課題番号)を共有
#   → (2)は英語論文でのローマ字共著など、氏名照合が外す共著関係を確実に拾う
function Blob($id){ $r=$resById[$id]; (@($r.sections.papers)+@($r.sections.grants)) -join ' ' }
function WorkKeys($id){ $r=$resById[$id]; $ks=New-Object System.Collections.Generic.HashSet[string]
  foreach($g in @($r.sections.grants)){
    $t=($g -replace '\s',''); if($t.Length -ge 12){ [void]$ks.Add('G:'+$t.Substring(0,[Math]::Min(22,$t.Length))) }
    foreach($m in [regex]::Matches($g,'課題番号[ID：:]*\s*([0-9A-Za-z]{6,})')){ [void]$ks.Add('K:'+$m.Groups[1].Value) }
  }
  foreach($p in @($r.sections.papers)){
    $t=($p -replace '\s',''); if($t.Length -ge 16){ [void]$ks.Add('P:'+$t.Substring(0,[Math]::Min(26,$t.Length))) }
  }
  return ,$ks
}
$blob=@{}; $gk=@{}; foreach($n in $ds){ $blob[$n.systemId]=Blob $n.systemId; $gk[$n.systemId]=WorkKeys $n.systemId }
$actual=New-Object System.Collections.Generic.List[object]
for($i=0;$i -lt $ds.Count;$i++){ for($j=$i+1;$j -lt $ds.Count;$j++){
  $a=$ds[$i]; $b=$ds[$j]
  $an=$a.name; $bn=$b.name; $ans=$an -replace ' ',''; $bns=$bn -replace ' ',''
  $nameHit = ($blob[$a.systemId] -match [regex]::Escape($bn)) -or ($blob[$a.systemId] -match [regex]::Escape($bns)) -or ($blob[$b.systemId] -match [regex]::Escape($an)) -or ($blob[$b.systemId] -match [regex]::Escape($ans))
  $grantHit=$false; foreach($k in $gk[$a.systemId]){ if($gk[$b.systemId].Contains($k)){ $grantHit=$true; break } }
  if($nameHit -or $grantHit){ $actual.Add(@{s=$i;t=$j}) }
}}
# 概念結合: コサイン類似、共有層>=1、ノードごとTopK
function Cos($x,$y){ $d=0;$nx=0;$ny=0; for($k=0;$k -lt 8;$k++){$d+=$x[$k]*$y[$k];$nx+=$x[$k]*$x[$k];$ny+=$y[$k]*$y[$k]}; if($nx*$ny -eq 0){return 0}; return $d/([math]::Sqrt($nx)*[math]::Sqrt($ny)) }
$cand=@{}
for($i=0;$i -lt $ds.Count;$i++){ for($j=$i+1;$j -lt $ds.Count;$j++){
  $shared=@($ds[$i].layers|Where-Object{$ds[$j].layers -contains $_}).Count
  if($shared -lt 1){continue}
  $c=Cos $ds[$i].vec $ds[$j].vec
  if($c -ge $CosMin){ if(-not $cand.ContainsKey($i)){$cand[$i]=@()}; if(-not $cand.ContainsKey($j)){$cand[$j]=@()}; $cand[$i]+=@{o=$j;c=$c}; $cand[$j]+=@{o=$i;c=$c} }
}}
$cset=@{}
foreach($i in $cand.Keys){ foreach($e in ($cand[$i]|Sort-Object{ -$_.c }|Select-Object -First $TopK)){ $k=([math]::Min($i,$e.o)).ToString()+'-'+([math]::Max($i,$e.o)).ToString(); if(-not $cset.ContainsKey($k)){$cset[$k]=@{s=[math]::Min($i,$e.o);t=[math]::Max($i,$e.o);w=$e.c}} } }
$concept=@($cset.Values)
Write-Host ("実結合 {0} / 概念結合 {1}" -f $actual.Count,$concept.Count)

# JSデータ構築
# 実結合ノード集合（ラベル間引き: 高スコア or 実結合ノードのみ氏名表示）
$actNodes=@{}; foreach($e in $actual){ $actNodes[$e.s]=$true; $actNodes[$e.t]=$true }
$nodeJs=@(); for($i=0;$i -lt $ds.Count;$i++){ $n=$ds[$i]
  $nm=$n.name -replace "'","’"; $af=(($n.affiliation -split ' / ')[0]) -replace "'","’"
  $lbl=($n.dsScore -ge 40 -or $actNodes.ContainsKey($i)).ToString().ToLower()
  $nodeJs+=("{{id:{0},name:'{1}',g:'{2}',s:{3},tri:{4},lbl:{7},lay:'{5}',aff:'{6}'}}" -f $i,$nm,$n.primaryLayer,$n.dsScore,($n.layerScore -eq 3).ToString().ToLower(),($n.layers -join '・'),$af,$lbl)
}
$edgeJs=@()
foreach($e in $actual){ $edgeJs+=("{{s:{0},t:{1},type:'a'}}" -f $e.s,$e.t) }
foreach($e in $concept){ $w=([double]$e.w).ToString('0.00',[Globalization.CultureInfo]::InvariantCulture); $edgeJs+=("{{s:{0},t:{1},type:'c',w:{2}}}" -f $e.s,$e.t,$w) }
$dataJs="const NODES=["+($nodeJs -join ',')+"];`nconst EDGES=["+($edgeJs -join ',')+"];`nconst STATS={total:$($cls.Count),ds:$($ds.Count),act:$($actual.Count),con:$($concept.Count)};"

$head=@'
<!DOCTYPE html><html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ダイバーシティ科学マップ 全体版｜DD-034</title>
<style>
:root{--ink:#1a2233;--sub:#5b6675;--line:#e2e6ee;--bg:#f7f9fc}*{box-sizing:border-box}
body{margin:0;font-family:"Segoe UI","Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;color:var(--ink);background:var(--bg)}
header{padding:16px 22px 12px;border-bottom:1px solid var(--line);background:#fff}
h1{font-size:18px;margin:0 0 4px}.def{font-size:12.5px;color:var(--sub);max-width:920px;line-height:1.6}.def b{color:var(--ink)}
.note{font-size:11.5px;color:var(--sub);margin-top:6px}.wrap{display:flex;flex-wrap:wrap}.graph{flex:1 1 660px;min-width:320px}
svg{width:100%;height:78vh;min-height:520px;display:block}aside{width:240px;padding:16px 18px;border-left:1px solid var(--line);background:#fff;font-size:12px}
aside h2{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--sub);margin:0 0 8px}
.leg{display:flex;align-items:center;gap:8px;margin:5px 0}.dot{width:13px;height:13px;border-radius:50%;flex:none}
.edge-c{stroke:#9fb0c8}.edge-a{stroke:#e8663d}
.lbl{font-size:9.5px;fill:var(--ink);paint-order:stroke;stroke:#fff;stroke-width:2.5px;stroke-linejoin:round;pointer-events:none}
circle.node{cursor:grab;stroke:#fff;stroke-width:1.2px}circle.tri{stroke:#f5b300;stroke-width:2.5px}
#tip{position:fixed;pointer-events:none;background:#1a2233;color:#fff;font-size:11.5px;padding:6px 9px;border-radius:6px;opacity:0;transition:opacity .1s;max-width:220px;line-height:1.5;z-index:9}
.foot{padding:8px 22px 16px;font-size:11px;color:var(--sub);border-top:1px solid var(--line);background:#fff}
.big{font-size:20px;font-weight:700;color:var(--ink)}
</style></head><body>
<header>
<h1>ダイバーシティ科学マップ ― 全体版 <span style="font-weight:400;color:#5b6675;font-size:13px">DD-034 / 埼玉大RDB 全434名</span></h1>
<div class="def"><b>ダイバーシティ科学</b>とは、人・社会・自然に存在する多様性を尊重するだけでなく、それらの相互作用を通じて生じる課題を分析し、公正で持続可能な社会の実現を目指す学際的研究領域である。</div>
<div class="note">※ 全434名を辞書ベースで一次抽出後、該当候補をLLM精読で1名ずつ再分類（純工学・一般教科教育等の偽陽性を除去）。ノードをドラッグできます。</div>
</header>
<div class="wrap"><div class="graph"><svg id="svg" viewBox="0 0 1360 900" preserveAspectRatio="xMidYMid meet"></svg></div>
<aside>
<h2>母集団</h2>
<div><span class="big" id="stDs"></span> / <span id="stTot"></span> 名がDS該当</div>
<h2 style="margin-top:14px">層（ノード色）</h2>
<div class="leg"><span class="dot" style="background:#7c4dff"></span>人の多様性</div>
<div class="leg"><span class="dot" style="background:#2196f3"></span>社会の多様性</div>
<div class="leg"><span class="dot" style="background:#43a047"></span>自然の多様性</div>
<div class="leg"><span class="dot" style="background:#fff;border:2.5px solid #f5b300"></span>三層横断（学際）</div>
<h2 style="margin-top:14px">エッジ</h2>
<div class="leg"><span style="display:inline-block;width:24px;height:0;border-top:3px solid #e8663d;flex:none"></span>実結合：共著・科研費</div>
<div class="leg"><span style="display:inline-block;width:24px;height:0;border-top:2px dashed #9fb0c8;flex:none"></span>概念結合：関係軸が近い</div>
<label style="display:flex;align-items:center;gap:7px;margin:8px 0 0;cursor:pointer;font-size:12px;color:#1a2233"><input type="checkbox" id="toggleConcept"> 概念結合を重ねて表示</label>
<h2 style="margin-top:14px">サイズ</h2><div style="color:#5b6675">DS該当度に比例。薄いノードは共同研究エッジ無し</div>
</aside></div>
<div class="foot" id="foot"></div><div id="tip"></div>
'@

$js=@'
<script>
const COL={'人':'#7c4dff','社会':'#2196f3','自然':'#43a047'};
const W=1360,H=900,svg=document.getElementById('svg'),NS='http://www.w3.org/2000/svg';
document.getElementById('stDs').textContent=STATS.ds;document.getElementById('stTot').textContent=STATS.total;
document.getElementById('foot').textContent='実線＝実結合 '+STATS.act+' 本（共著・科研費共同）＝実際に一緒に研究した関係。既定では共同研究ネットワークのみ表示。右のチェックで概念結合 '+STATS.con+' 本（関係軸が近い）を重ねられます。ノードにカーソルを当てると、その人の直接の共同研究者だけが強調されます。';
const rad=n=>4+n.s/11;
const actualE=EDGES.filter(e=>e.type==='a'),conceptE=EDGES.filter(e=>e.type==='c');
NODES.forEach(n=>{n.adj=new Set();});
actualE.forEach(e=>{NODES[e.s].adj.add(e.t);NODES[e.t].adj.add(e.s);});
NODES.forEach((n,i)=>{const a=i/NODES.length*6.283;const R=n.adj.size===0?370:150;n.x=W/2+Math.cos(a)*R;n.y=H/2+Math.sin(a)*R*0.62;n.vx=0;n.vy=0;});
svg.innerHTML='<g id="gc"></g><g id="ge"></g><g id="gn"></g>';
const gc=svg.querySelector('#gc'),ge=svg.querySelector('#ge'),gn=svg.querySelector('#gn');
gc.style.display='none';
conceptE.forEach(e=>{const l=document.createElementNS(NS,'line');l.setAttribute('class','edge-c');l.setAttribute('stroke-dasharray','4 3');l.setAttribute('stroke-width',Math.max(.6,(e.w-0.88)*6));l.setAttribute('opacity',0.5);e._el=l;gc.appendChild(l);});
actualE.forEach(e=>{const l=document.createElementNS(NS,'line');l.setAttribute('class','edge-a');l.setAttribute('stroke-width',2.4);e._el=l;ge.appendChild(l);});
NODES.forEach(n=>{const c=document.createElementNS(NS,'circle');c.setAttribute('class','node'+(n.tri?' tri':''));c.setAttribute('r',rad(n));c.setAttribute('fill',COL[n.g]||'#9e9e9e');if(n.adj.size===0)c.setAttribute('opacity',0.45);n._el=c;gn.appendChild(c);
 if(n.lbl||n.adj.size>0){const t=document.createElementNS(NS,'text');t.setAttribute('class','lbl');t.setAttribute('text-anchor','middle');t.textContent=n.name;if(n.adj.size===0)t.setAttribute('opacity',0.5);n._t=t;gn.appendChild(t);}
 c.addEventListener('mousedown',ev=>{drag=n;ev.preventDefault();});
 c.addEventListener('mouseenter',()=>hoverOn(n));c.addEventListener('mousemove',ev=>showTip(ev,n));c.addEventListener('mouseleave',()=>{hoverOff();hideTip();});});
function tick(){for(let i=0;i<NODES.length;i++)for(let j=i+1;j<NODES.length;j++){const a=NODES[i],b=NODES[j];let dx=a.x-b.x,dy=a.y-b.y,d2=dx*dx+dy*dy||1,d=Math.sqrt(d2);const rep=2500/d2;const fx=dx/d*rep,fy=dy/d*rep;a.vx+=fx;a.vy+=fy;b.vx-=fx;b.vy-=fy;}
 actualE.forEach(e=>{const a=NODES[e.s],b=NODES[e.t];let dx=b.x-a.x,dy=b.y-a.y,d=Math.sqrt(dx*dx+dy*dy)||1;const k=0.06*(d-62);const fx=dx/d*k,fy=dy/d*k;a.vx+=fx;a.vy+=fy;b.vx-=fx;b.vy-=fy;});
 NODES.forEach(n=>{n.vx+=(W/2-n.x)*0.006;n.vy+=(H/2-n.y)*0.009;if(n===drag)return;n.x+=n.vx*0.8;n.y+=n.vy*0.8;n.vx*=0.82;n.vy*=0.82;n.x=Math.max(30,Math.min(W-30,n.x));n.y=Math.max(24,Math.min(H-24,n.y));});}
function render(){if(gc.style.display!=='none')conceptE.forEach(e=>{const a=NODES[e.s],b=NODES[e.t];e._el.setAttribute('x1',a.x);e._el.setAttribute('y1',a.y);e._el.setAttribute('x2',b.x);e._el.setAttribute('y2',b.y);});
 actualE.forEach(e=>{const a=NODES[e.s],b=NODES[e.t];e._el.setAttribute('x1',a.x);e._el.setAttribute('y1',a.y);e._el.setAttribute('x2',b.x);e._el.setAttribute('y2',b.y);});
 NODES.forEach(n=>{n._el.setAttribute('cx',n.x);n._el.setAttribute('cy',n.y);if(n._t){n._t.setAttribute('x',n.x);n._t.setAttribute('y',n.y-rad(n)-3);}});}
let drag=null;const tip=document.getElementById('tip');
function hoverOn(n){NODES.forEach(m=>{const on=(m===n)||n.adj.has(m.id);m._el.style.opacity=on?1:0.1;if(m._t)m._t.style.opacity=on?1:0.06;});actualE.forEach(e=>{e._el.style.opacity=(e.s===n.id||e.t===n.id)?1:0.05;});}
function hoverOff(){NODES.forEach(m=>{m._el.style.opacity=(m.adj.size===0?0.45:1);if(m._t)m._t.style.opacity=(m.adj.size===0?0.5:1);});actualE.forEach(e=>e._el.style.opacity=1);}
function showTip(ev,n){tip.innerHTML='<b>'+n.name+'</b><br>'+n.aff+'<br>層: '+n.lay+'／DS該当度: '+n.s+'<br>直接の共同研究者: '+n.adj.size+'名';tip.style.left=(ev.clientX+12)+'px';tip.style.top=(ev.clientY+12)+'px';tip.style.opacity=1;}
function hideTip(){tip.style.opacity=0;}
document.getElementById('toggleConcept').addEventListener('change',e=>{gc.style.display=e.target.checked?'':'none';render();});
addEventListener('mousemove',ev=>{if(!drag)return;const r=svg.getBoundingClientRect();drag.x=(ev.clientX-r.left)/r.width*W;drag.y=(ev.clientY-r.top)/r.height*H;drag.vx=drag.vy=0;});
addEventListener('mouseup',()=>drag=null);
for(let k=0;k<340;k++)tick();
function loop(){for(let k=0;k<2;k++)tick();render();requestAnimationFrame(loop);}loop();
</script></body></html>
'@

$html=$head+"`n<script>`n"+$dataJs+"`n</script>`n"+$js
$outHtml=Join-Path $RepoRoot 'doc/DD/DD-034/full-map.html'
[IO.File]::WriteAllText($outHtml,$html,(New-Object Text.UTF8Encoding($false)))
Write-Host ("出力: {0}" -f $outHtml) -ForegroundColor Green