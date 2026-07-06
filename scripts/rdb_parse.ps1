<#
.SYNOPSIS
  rdb_fetch.ps1 が取得した詳細HTMLを構造化JSONに変換する。DD-034-1 Phase1。

.DESCRIPTION
  outputs/rdb/html/*.html を解析し、氏名/所属/職名/各セクション(研究キーワード・研究分野・論文・MISC・
  書籍・所属学協会・科研費 等)を抽出して outputs/rdb/researchers.json に出力する。
  HTML構造: <span id="to_KEY">■ ラベル</span> の直後の <div class="fileArea"> 群が各項目。

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/rdb_parse.ps1
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$OutDir  = Join-Path $RepoRoot 'outputs/rdb'
$HtmlDir = Join-Path $OutDir 'html'
$JsonOut = Join-Path $OutDir 'researchers.json'

if (-not (Test-Path $HtmlDir)) { throw "HTMLキャッシュがありません: $HtmlDir (先に rdb_fetch.ps1 を実行)" }

function Clean-Text([string]$s) {
  if ($null -eq $s) { return '' }
  $s = $s -replace '(?s)<script.*?</script>', ' '
  $s = $s -replace '<br\s*/?>', "`n"
  $s = $s -replace '<[^>]+>', ' '
  $s = $s -replace '&nbsp;|&#160;', ' '
  $s = $s -replace '&amp;', '&' -replace '&lt;?', '<' -replace '&gt;?', '>' -replace '&quot;?', '"' -replace '&#039;?', "'"
  $s = $s -replace '[　\t ]+', ' '          # 全角空白/タブ/空白を1つに
  $s = ($s -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne '' }) -join ' '
  return $s.Trim()
}

# ラベル -> 正規化フィールド名
$fieldMap = @{
  '研究キーワード'                       = 'keywords'
  '研究分野'                             = 'fields'
  '論文'                                 = 'papers'
  'MISC'                                 = 'misc'
  '書籍等出版物'                         = 'books'
  '所属学協会'                           = 'societies'
  '共同研究・競争的資金等の研究課題'     = 'grants'
  '講演・口頭発表等'                     = 'talks'
  '委員歴'                               = 'committees'
  '社会貢献活動'                         = 'social'
  '受賞'                                 = 'awards'
  '経歴'                                 = 'career'
  '学位'                                 = 'degrees'
}

$files = Get-ChildItem $HtmlDir -Filter *.html
Write-Host ("解析対象: {0} ファイル" -f $files.Count) -ForegroundColor Cyan

$records = New-Object System.Collections.Generic.List[object]
$n = 0
foreach ($f in $files) {
  $n++
  $id = [IO.Path]::GetFileNameWithoutExtension($f.FullName)
  $html = [IO.File]::ReadAllText($f.FullName, [Text.Encoding]::UTF8)

  # 氏名（title の "(" より前）
  $name = ''
  $mt = [regex]::Match($html, '(?s)<title>(.*?)</title>')
  if ($mt.Success) { $name = (Clean-Text ($mt.Groups[1].Value -replace '[（(].*$', '')) }

  # 所属・職名
  $affil = [regex]::Matches($html, 'style-detail-affiliation">([^<]*)<') | ForEach-Object { Clean-Text $_.Groups[1].Value } | Where-Object { $_ } | Select-Object -Unique
  $pos   = [regex]::Matches($html, 'style-detail-position">([^<]*)<')    | ForEach-Object { Clean-Text $_.Groups[1].Value } | Where-Object { $_ } | Select-Object -Unique

  # セクション抽出: <span id="to_KEY">■ ラベル</span> ... 次の to_ まで
  $sections = [ordered]@{}
  $parts = $html -split '<span id="to_'
  for ($k = 1; $k -lt $parts.Count; $k++) {
    $chunk = $parts[$k]
    $ml = [regex]::Match($chunk, '^[^"]*">■\s*([^<]+?)\s*</span>')
    if (-not $ml.Success) { continue }
    $label = ($ml.Groups[1].Value).Trim()
    $items = [regex]::Matches($chunk, '(?s)<div class="fileArea">(.*?)</div>') |
             ForEach-Object { Clean-Text $_.Groups[1].Value } | Where-Object { $_ }
    if (-not $items) { continue }
    $key = if ($fieldMap.ContainsKey($label)) { $fieldMap[$label] } else { $label }
    $sections[$key] = @($items)
  }

  $records.Add([ordered]@{
    systemId     = $id
    name         = $name
    affiliations = @($affil)
    positions    = @($pos)
    detailUrl    = "https://rdb.eva.saitama-u.ac.jp/search/detail.html?systemId=$id&lang=ja"
    keywords     = @($sections['keywords'] | Where-Object { $_ })
    fields       = @($sections['fields']   | Where-Object { $_ })
    counts       = [ordered]@{
      papers  = @($sections['papers']).Count
      grants  = @($sections['grants']).Count
      books   = @($sections['books']).Count
    }
    sections     = $sections
  })
}

$json = $records | ConvertTo-Json -Depth 8
[IO.File]::WriteAllText($JsonOut, $json, (New-Object Text.UTF8Encoding($false)))

# サマリ
$withKw = ($records | Where-Object { $_.keywords.Count -gt 0 }).Count
$withGr = ($records | Where-Object { $_.counts.grants -gt 0 }).Count
Write-Host ("=> {0} 名を {1} に出力" -f $records.Count, $JsonOut) -ForegroundColor Green
Write-Host ("   研究キーワードあり: {0} / 科研費あり: {1}" -f $withKw, $withGr)
