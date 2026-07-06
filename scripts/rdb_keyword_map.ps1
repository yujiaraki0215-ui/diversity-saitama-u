<#
.SYNOPSIS
  ダイバーシティ科学の概念共起マップ(自己完結HTML)を生成。DD-034-1。
.DESCRIPTION
  3層タクソノミーの正準概念(ジェンダー・障害・包摂・生物多様性・防災…)を各研究者の
  キーワード/分野/論文から語彙検出し、同一研究者内で共起する概念どうしを結ぶ。
  ノード=概念(色=層, サイズ=出現研究者数), エッジ=共起(太さ=共起研究者数)。
  研究者ネットワークの"根拠"＝テーマ構造を示す。出力: doc/DD/DD-034/keyword-cooccurrence-map.html
.PARAMETER MinNode  概念の最小出現研究者数(既定3)
.PARAMETER MinEdge  エッジの最小共起研究者数(既定2)
.PARAMETER OnlyDS   $true=精読81名のみ / $false=全434名
#>
[CmdletBinding()]
param([int]$MinNode=3,[int]$MinEdge=2,[bool]$OnlyDS=$true)
$ErrorActionPreference='Stop'
$RepoRoot=Split-Path -Parent $PSScriptRoot
$OutDir=Join-Path $RepoRoot 'outputs/rdb'
$cls=Get-Content -Raw -Encoding UTF8 (Join-Path $OutDir 'classification-reviewed.json')|ConvertFrom-Json
$res=Get-Content -Raw -Encoding UTF8 (Join-Path $OutDir 'researchers.json')|ConvertFrom-Json
$resById=@{}; foreach($r in $res){ $resById[$r.systemId]=$r }
$target = if($OnlyDS){ @($cls|Where-Object{$_.isDs}) } else { $cls }
Write-Host ("対象研究者: {0}名" -f $target.Count) -ForegroundColor Cyan

# 正準概念(ラベル/層/検出パターン)
$CON=@(
 @{k='ジェンダー';g='人';p='ジェンダー|男女共同参画'}
 @{k='セクシュアリティ';g='人';p='セクシュアリ|性の多様性|性教育|LGBT|クィア'}
 @{k='障害・特別支援';g='人';p='障害|障がい|特別支援|インクルーシブ教育|発達障害|合理的配慮'}
 @{k='多文化・移民';g='人';p='多文化|外国人|外国につながる|移民|難民'}
 @{k='日本語・言語';g='人';p='日本語教育|第二言語|言語習得'}
 @{k='人種・マイノリティ';g='人';p='人種|民族|マイノリ'}
 @{k='貧困・格差';g='人';p='貧困|格差|社会経済的'}
 @{k='ケア';g='人';p='ケア(?!ース)'}
 @{k='女性・フェミニズム';g='人';p='女性|フェミニ'}
 @{k='子ども・家族';g='人';p='子ども|子供|家族|保育|乳幼児|児童'}
 @{k='高齢・年齢';g='人';p='高齢|年齢'}
 @{k='地域・まちづくり';g='社会';p='地域|まちづくり|地方創生|地方'}
 @{k='学校・教育制度';g='社会';p='学校|教育制度|教育行政|教育政策|教育機会'}
 @{k='労働・働き方';g='社会';p='労働|働き方|非正規|雇用'}
 @{k='制度・政策';g='社会';p='制度|政策|公共政策|財政'}
 @{k='ガバナンス・行政';g='社会';p='ガバナンス|行政'}
 @{k='包摂';g='社会';p='包摂|インクルー'}
 @{k='公正・社会正義';g='社会';p='公正|社会正義'}
 @{k='福祉・社会保障';g='社会';p='福祉|社会保障|生活保護'}
 @{k='市民・参加';g='社会';p='市民|参加型|シティズンシップ'}
 @{k='社会運動';g='社会';p='社会運動'}
 @{k='生物多様性・生態系';g='自然';p='生物多様性|生態系|生態学|保全生態|植生'}
 @{k='環境';g='自然';p='環境保全|環境政策|環境教育|環境計画|環境影響'}
 @{k='気候変動';g='自然';p='気候変動|気候|温暖化'}
 @{k='防災・減災';g='自然';p='防災|減災|災害|復興'}
 @{k='持続可能性';g='自然';p='持続可能|サステナ|SDGs'}
 @{k='循環型社会';g='自然';p='循環型|リサイクル'}
 @{k='農業・資源';g='自然';p='農業|農村|資源管理|水資源|森林'}
 @{k='人権';g='横断';p='人権|権利'}
 @{k='レジリエンス';g='横断';p='レジリエンス'}
 @{k='ウェルビーイング・健康';g='横断';p='ウェルビーイング|well-being|健康|保健'}
 @{k='社会実装・実践';g='横断';p='社会実装|実践研究|授業実践'}
 @{k='共生';g='横断';p='共生'}
 @{k='平和・国際協力';g='横断';p='平和|人道|国際協力|開発'}
)
function Blob($id){ $r=$resById[$id]; ((@($r.keywords))*3 + @($r.fields)*2 + @($r.sections.papers|Select-Object -First 15) + @($r.sections.grants|Select-Object -First 8)) -join ' ' }

$freq=@{}; foreach($c in $CON){ $freq[$c.k]=0 }
$pair=@{}
foreach($n in $target){
  $b=Blob $n.systemId
  $present=@(); foreach($c in $CON){ if($b -match $c.p){ $present+=$c.k } }
  $present=@($present|Select-Object -Unique)
  foreach($k in $present){ $freq[$k]++ }
  for($i=0;$i -lt $present.Count;$i++){ for($j=$i+1;$j -lt $present.Count;$j++){
    $a=$present[$i];$c2=$present[$j]; $key= if($a -lt $c2){"$a`t$c2"}else{"$c2`t$a"}
    $pair[$key]=([int]$pair[$key])+1
  }}
}
$grp=@{}; foreach($c in $CON){ $grp[$c.k]=$c.g }
# ノード(頻度>=MinNode)
$keep=@($CON|Where-Object{ $freq[$_.k] -ge $MinNode }|ForEach-Object{ $_.k })
$idx=@{}; for($i=0;$i -lt $keep.Count;$i++){ $idx[$keep[$i]]=$i }
$nodeJs=@(); foreach($k in $keep){ $nodeJs+=("{{name:'{0}',g:'{1}',f:{2}}}" -f $k,$grp[$k],$freq[$k]) }
# エッジ(共起>=MinEdge, 両端がkeep)
$edgeJs=@()
foreach($e in $pair.GetEnumerator()){ if($e.Value -lt $MinEdge){continue}; $ab=$e.Key -split "`t"; if(($idx.ContainsKey($ab[0])) -and ($idx.ContainsKey($ab[1]))){ $edgeJs+=("{{s:{0},t:{1},w:{2}}}" -f $idx[$ab[0]],$idx[$ab[1]],$e.Value) } }
Write-Host ("概念ノード {0} / 共起エッジ {1}" -f $keep.Count,$edgeJs.Count)
$dataJs="const NODES=["+($nodeJs -join ',')+"];`nconst EDGES=["+($edgeJs -join ',')+"];`nconst META={n:$($target.Count),ds:$($OnlyDS.ToString().ToLower())};"

$head=@'
<!DOCTYPE html><html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ダイバーシティ科学 概念共起マップ｜DD-034</title>
<style>
:root{--ink:#1a2233;--sub:#5b6675;--line:#e2e6ee;--bg:#f7f9fc}*{box-sizing:border-box}
body{margin:0;font-family:"Segoe UI","Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;color:var(--ink);background:var(--bg)}
header{padding:16px 22px 12px;border-bottom:1px solid var(--line);background:#fff}
h1{font-size:18px;margin:0 0 4px}.def{font-size:12.5px;color:var(--sub);max-width:960px;line-height:1.6}.def b{color:var(--ink)}
.note{font-size:11.5px;color:var(--sub);margin-top:6px}.wrap{display:flex;flex-wrap:wrap}.graph{flex:1 1 680px;min-width:320px}
svg{width:100%;height:80vh;min-height:540px;display:block}aside{width:230px;padding:16px 18px;border-left:1px solid var(--line);background:#fff;font-size:12px}
aside h2{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--sub);margin:0 0 8px}
.leg{display:flex;align-items:center;gap:8px;margin:6px 0}.dot{width:13px;height:13px;border-radius:50%;flex:none}
.edge{stroke:#c3ccd8}
.lbl{font-size:11px;fill:var(--ink);paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round;pointer-events:none;font-weight:600}
circle.node{cursor:grab;stroke:#fff;stroke-width:1.5px}
#tip{position:fixed;pointer-events:none;background:#1a2233;color:#fff;font-size:11.5px;padding:6px 9px;border-radius:6px;opacity:0;transition:opacity .1s;max-width:230px;line-height:1.5;z-index:9}
.foot{padding:8px 22px 16px;font-size:11px;color:var(--sub);border-top:1px solid var(--line);background:#fff}
.big{font-size:20px;font-weight:700;color:var(--ink)}
</style></head><body>
<header>
<h1>ダイバーシティ科学 ― 概念共起マップ <span style="font-weight:400;color:#5b6675;font-size:13px">DD-034 / 埼玉大RDB</span></h1>
<div class="def">研究者の業績から<b>3層タクソノミーの概念</b>（ジェンダー・障害・包摂・生物多様性・防災・持続可能性…）を検出し、<b>同一研究者が併せ持つ概念どうしを線で結んだ</b>。太い線ほど多くの研究者で共起。研究者ネットワークの土台＝<b>領域を構成するテーマの結びつき</b>を示す。</div>
<div class="note">※ ノード＝概念（色＝層、サイズ＝出現研究者数）／エッジ＝共起（太さ＝共起研究者数）。ノードをドラッグできます。</div>
</header>
<div class="wrap"><div class="graph"><svg id="svg" viewBox="0 0 1360 900" preserveAspectRatio="xMidYMid meet"></svg></div>
<aside>
<h2>対象</h2><div><span class="big" id="mN"></span> 名の業績から抽出</div>
<h2 style="margin-top:14px">概念の層（色）</h2>
<div class="leg"><span class="dot" style="background:#7b4fd0"></span>人の多様性</div>
<div class="leg"><span class="dot" style="background:#2f7fd6"></span>社会の多様性</div>
<div class="leg"><span class="dot" style="background:#3f9d4a"></span>地球・自然の多様性</div>
<div class="leg"><span class="dot" style="background:#e0a400"></span>3層をつなぐ概念<br><small style="color:#5b6675"></small></div>
<h2 style="margin-top:14px">見方</h2>
<div style="color:#5b6675;line-height:1.6">近くに集まる概念＝同じ研究者が扱うテーマ塊。層をまたぐ太い線＝学際の芽。</div>
</aside></div>
<div class="foot" id="foot"></div><div id="tip"></div>
'@

$js=@'
<script>
const COL={'人':'#7b4fd0','社会':'#2f7fd6','自然':'#3f9d4a','横断':'#e0a400'};
const W=1360,H=900,svg=document.getElementById('svg'),NS='http://www.w3.org/2000/svg';
document.getElementById('mN').textContent=META.n;
document.getElementById('foot').textContent='ノード '+NODES.length+' 概念／共起エッジ '+EDGES.length+' 本。'+META.n+'名の研究者の業績から3層タクソノミー概念を語彙検出し、同一研究者内の共起を集計。太さ＝共起研究者数、サイズ＝出現研究者数。';
const rad=n=>7+Math.sqrt(n.f)*3.4;
NODES.forEach((n,i)=>{const a=i/NODES.length*6.283;n.x=W/2+Math.cos(a)*300;n.y=H/2+Math.sin(a)*250;n.vx=0;n.vy=0;n.adj=new Set();});
EDGES.forEach(e=>{NODES[e.s].adj.add(e.t);NODES[e.t].adj.add(e.s);});
svg.innerHTML='<g id="ge"></g><g id="gn"></g>';
const ge=svg.querySelector('#ge'),gn=svg.querySelector('#gn');
EDGES.forEach(e=>{const l=document.createElementNS(NS,'line');l.setAttribute('class','edge');l.setAttribute('stroke-width',Math.min(9,e.w*1.6));l.setAttribute('opacity',0.55);e._el=l;ge.appendChild(l);});
NODES.forEach(n=>{const c=document.createElementNS(NS,'circle');c.setAttribute('class','node');c.setAttribute('r',rad(n));c.setAttribute('fill',COL[n.g]||'#9e9e9e');n._el=c;gn.appendChild(c);
 const t=document.createElementNS(NS,'text');t.setAttribute('class','lbl');t.setAttribute('text-anchor','middle');t.textContent=n.name;n._t=t;gn.appendChild(t);
 c.addEventListener('mousedown',ev=>{drag=n;ev.preventDefault();});
 c.addEventListener('mouseenter',()=>hoverOn(n));c.addEventListener('mousemove',ev=>showTip(ev,n));c.addEventListener('mouseleave',()=>{hoverOff();hideTip();});});
function tick(){for(let i=0;i<NODES.length;i++)for(let j=i+1;j<NODES.length;j++){const a=NODES[i],b=NODES[j];let dx=a.x-b.x,dy=a.y-b.y,d2=dx*dx+dy*dy||1,d=Math.sqrt(d2);const rep=24000/d2;const fx=dx/d*rep,fy=dy/d*rep;a.vx+=fx;a.vy+=fy;b.vx-=fx;b.vy-=fy;}
 EDGES.forEach(e=>{const a=NODES[e.s],b=NODES[e.t];let dx=b.x-a.x,dy=b.y-a.y,d=Math.sqrt(dx*dx+dy*dy)||1;const tg=Math.max(105,215-e.w*7);const k=0.012*(d-tg);const fx=dx/d*k,fy=dy/d*k;a.vx+=fx;a.vy+=fy;b.vx-=fx;b.vy-=fy;});
 NODES.forEach(n=>{n.vx+=(W/2-n.x)*0.0022;n.vy+=(H/2-n.y)*0.0022;if(n===drag)return;n.x+=n.vx*0.85;n.y+=n.vy*0.85;n.vx*=0.8;n.vy*=0.8;n.x=Math.max(40,Math.min(W-40,n.x));n.y=Math.max(30,Math.min(H-30,n.y));});}
function render(){EDGES.forEach(e=>{const a=NODES[e.s],b=NODES[e.t];e._el.setAttribute('x1',a.x);e._el.setAttribute('y1',a.y);e._el.setAttribute('x2',b.x);e._el.setAttribute('y2',b.y);});NODES.forEach(n=>{n._el.setAttribute('cx',n.x);n._el.setAttribute('cy',n.y);n._t.setAttribute('x',n.x);n._t.setAttribute('y',n.y-rad(n)-4);});}
let drag=null;const tip=document.getElementById('tip');
function hoverOn(n){NODES.forEach(m=>{const on=(m===n)||n.adj.has(NODES.indexOf(m));m._el.style.opacity=on?1:0.12;m._t.style.opacity=on?1:0.08;});EDGES.forEach(e=>{e._el.style.opacity=(NODES[e.s]===n||NODES[e.t]===n)?0.85:0.05;});}
function hoverOff(){NODES.forEach(m=>{m._el.style.opacity=1;m._t.style.opacity=1;});EDGES.forEach(e=>e._el.style.opacity=0.55);}
function showTip(ev,n){tip.innerHTML='<b>'+n.name+'</b><br>出現: '+n.f+'名／直接つながる概念: '+n.adj.size;tip.style.left=(ev.clientX+12)+'px';tip.style.top=(ev.clientY+12)+'px';tip.style.opacity=1;}
function hideTip(){tip.style.opacity=0;}
addEventListener('mousemove',ev=>{if(!drag)return;const r=svg.getBoundingClientRect();drag.x=(ev.clientX-r.left)/r.width*W;drag.y=(ev.clientY-r.top)/r.height*H;drag.vx=drag.vy=0;});
addEventListener('mouseup',()=>drag=null);
for(let k=0;k<600;k++)tick();
function loop(){for(let k=0;k<2;k++)tick();render();requestAnimationFrame(loop);}loop();
</script></body></html>
'@

$html=$head+"`n<script>`n"+$dataJs+"`n</script>`n"+$js
$outHtml=Join-Path $RepoRoot 'doc/DD/DD-034/keyword-cooccurrence-map.html'
[IO.File]::WriteAllText($outHtml,$html,(New-Object Text.UTF8Encoding($false)))
Write-Host ("出力: {0}" -f $outHtml) -ForegroundColor Green
