<#
.SYNOPSIS
  researchers.json 全434名を「ダイバーシティ科学」スキーマ(3層×関係軸8種)で辞書ベース自動分類する。DD-034-1 Phase4(全数)。
.DESCRIPTION
  各研究者の 研究キーワード(重み3)/研究分野(重み2)/論文・科研費タイトル等(重み1) を語彙照合し、
  3層タグ・関係軸8スコア(0-2)・DS該当度(0-100)・該当判定を付与。
  スキーマ: doc/DD/DD-034/classification-schema.json / diversity-science-taxonomy.md
  注意: LLM精読でなく規則ベースの一次近似。偽陽性/偽陰性あり(副学長レビューで調整)。
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/rdb_classify.ps1
#>
[CmdletBinding()]
param([int]$ScoreMin=15,[int]$RelMin=1)   # 閾値を低く設定（副学長方針: 人数を広く拾う）
$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$OutDir   = Join-Path $RepoRoot 'outputs/rdb'
$InJson   = Join-Path $OutDir 'researchers.json'
$OutJson  = Join-Path $OutDir 'classification-full.json'
$OutCsv   = Join-Path $OutDir 'classification-full.csv'
if (-not (Test-Path $InJson)) { throw "researchers.json がありません。先に rdb_parse.ps1 を実行。" }

# ---- 語彙定義 ----
# 層(偽陽性抑制のため生態層はバレ語『生物』単独では発火させない)
# 提示された3層の細目に合わせて拡充（人数を広く拾う方針）
$L_human = 'ジェンダー|セクシュアリ|フェミニ|LGBT|クィア|トランスジェンダー|性の多様性|性教育|障害|障がい|特別支援|インクルーシブ教育|合理的配慮|高齢|高齢者|年齢|世代|エイジ|文化|多文化|異文化|外国人|外国につながる|移民|難民|留学生|国籍|言語|日本語教育|マイノリ|人種|民族|宗教|信仰|女性|男女共同参画|貧困|格差|社会経済的|ケア|家族|ひとり親|子ども|子供|多様な性'
$L_social = '地域社会|コミュニティ|まちづくり|地方創生|地域連携|自治体|学校|公共政策|行政|ガバナンス|制度|政策|労働|働き方|非正規|雇用|組織|包摂|社会的包摂|公正|社会正義|市民|シティズンシップ|参加型|福祉|NPO|協働|地域づくり|過疎|人口減少'
$L_eco = '生態学|生態系|生物多様性|生物多様|保全生態|保全|ネイチャーポジティブ|環境|気候変動|気候|温暖化|防災|減災|流域|河川|海洋|湿地|里山|森林|植生|環境保全|環境政策|環境教育|環境配慮|持続可能|サステナ|循環型|農業|食料|資源管理|水資源|生物資源保全'
# 工学的『環境』文脈の偽陽性を除去
$L_eco_excl = '環境負荷低減|環境浄化|環境調和材料|環境影響評価|環境動態解析|環境放射|環境試料|環境発電|環境振動|生体材料|生物物理|生物のアコースティック|微生物の活動'

# 関係軸8種（配列で保持。[ordered]のキー参照バグ回避）
$AX = @(
  @{ k='human_rights';          p='人権|権利|ライツ|差別|平等|エクイティ|尊厳' }
  @{ k='inclusion';             p='包摂|インクルー|共生|多文化共生|アクセシビリティ|合理的配慮|参加型|社会参加' }
  @{ k='justice';               p='公正|社会正義|正義|格差是正|不平等|フェアネス|ジャスティス' }
  @{ k='sustainability';        p='持続可能|サステナ|SDGs|循環型|ネイチャーポジティブ|環境保全|脱炭素|カーボン' }
  @{ k='resilience';            p='レジリエンス|防災|減災|復興|脆弱性|BCP|業務継続|危機管理' }
  @{ k='wellbeing';             p='ウェルビーイング|well-being|福祉|健康|QOL|生活の質|ケア|こころ' }
  @{ k='social_implementation'; p='社会実装|実装|実践研究|授業実践|政策提言|産学|システム構築|開発と応用|教材開発|モデル開発' }
  @{ k='regional_collaboration';p='地域連携|地域貢献|自治体|まちづくり|地方|産学官|コミュニティ|地域社会|地域研究' }
)

function Hits($text, $pat) { if ((-not $text) -or (-not $pat)) { return 0 }; return ([regex]::Matches($text, $pat)).Count }

$data = Get-Content -Raw -Encoding UTF8 $InJson | ConvertFrom-Json
$out = New-Object System.Collections.Generic.List[object]

foreach ($r in $data) {
  $kw    = (@($r.keywords) -join ' ')
  $fld   = (@($r.fields) -join ' ')
  # タイトル系(論文上位20＋科研費＋MISC＋社会貢献)
  $ttl   = ((@($r.sections.papers | Select-Object -First 20) + @($r.sections.grants) + @($r.sections.social) + @($r.sections.committees)) -join ' ')
  # 生態層の偽陽性語を除去してから照合
  $ecoKw  = (Hits ($kw  -replace $L_eco_excl,'') $L_eco)
  $ecoFld = (Hits ($fld -replace $L_eco_excl,'') $L_eco)
  $ecoTtl = (Hits ($ttl -replace $L_eco_excl,'') $L_eco)

  # 層の重み付きヒット
  $wH = (Hits $kw $L_human)*3 + (Hits $fld $L_human)*2 + (Hits $ttl $L_human)*1
  $wS = (Hits $kw $L_social)*3 + (Hits $fld $L_social)*2 + (Hits $ttl $L_social)*1
  $wE = $ecoKw*3 + $ecoFld*2 + $ecoTtl*1

  $layers = @()
  if ($wH -ge 3) { $layers += '人' }
  if ($wS -ge 3) { $layers += '社会' }
  if ($wE -ge 3) { $layers += '自然' }

  # 主層(色)
  $pri = '非'
  $mx = [Math]::Max($wH,[Math]::Max($wS,$wE))
  if ($mx -ge 3) { if ($wH -eq $mx){$pri='人'} elseif ($wS -eq $mx){$pri='社会'} else {$pri='自然'} }

  # 関係軸スコア
  $vec = @(); $relSum = 0
  foreach ($a in $AX) {
    $w = (Hits $kw $a.p)*3 + (Hits $fld $a.p)*2 + (Hits $ttl $a.p)*1
    $sc = if ($w -ge 4) {2} elseif ($w -ge 1) {1} else {0}
    $vec += $sc; $relSum += $sc
  }

  $layerScore = $layers.Count
  $dsScore = [Math]::Round($layerScore/3*40 + [Math]::Min($relSum,16)/16*60)
  $isDs = ($layerScore -ge 1 -and $relSum -ge $RelMin -and $dsScore -ge $ScoreMin)

  $out.Add([ordered]@{
    systemId=$r.systemId; name=$r.name; affiliation=($r.affiliations -join ' / ')
    primaryLayer=$pri; layers=$layers; layerScore=$layerScore
    vec=$vec; relSum=$relSum; dsScore=$dsScore; isDs=$isDs
  })
}

# 出力
[IO.File]::WriteAllText($OutJson, ($out | ConvertTo-Json -Depth 6), (New-Object Text.UTF8Encoding($false)))
$axNames = @($AX | ForEach-Object { $_.k })
$header = 'name,affiliation,primaryLayer,layers,' + ($axNames -join ',') + ',layerScore,relSum,dsScore,isDs'
$lines = @($header)
foreach ($o in $out) {
  $lines += ('"{0}","{1}",{2},{3},{4},{5},{6},{7},{8}' -f $o.name,($o.affiliation -replace '"',''),$o.primaryLayer,($o.layers -join '|'),($o.vec -join ','),$o.layerScore,$o.relSum,$o.dsScore,$o.isDs)
}
[IO.File]::WriteAllText($OutCsv, ($lines -join "`r`n"), (New-Object Text.UTF8Encoding($true)))

# サマリ
$ds = @($out | Where-Object { $_.isDs })
Write-Host ("=== 全 {0} 名 / DS該当 {1} 名 ({2:P0}) ===" -f $out.Count, $ds.Count, ($ds.Count/$out.Count)) -ForegroundColor Green
Write-Host "層別(主層) DS内訳:"
$ds | Group-Object primaryLayer | Sort-Object Count -Descending | ForEach-Object { Write-Host ("  {0,-4} {1}" -f $_.Name, $_.Count) }
Write-Host "層数別 DS内訳:"
$ds | Group-Object layerScore | Sort-Object Name | ForEach-Object { Write-Host ("  {0}層 {1}名" -f $_.Name, $_.Count) }
Write-Host ("DS該当度 上位10:")
$ds | Sort-Object dsScore -Descending | Select-Object -First 10 | ForEach-Object { Write-Host ("  {0,3} {1} [{2}] {3}" -f $_.dsScore, $_.name, ($_.layers -join '・'), (($_.affiliation -split ' / ')[0])) }
Write-Host ("出力: {0} , {1}" -f $OutJson, $OutCsv)