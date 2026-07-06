<#
.SYNOPSIS
  埼玉大学 研究者総覧(RDB)から全教員の systemId を列挙し、各研究者の詳細HTMLを取得してキャッシュする。
  DD-034-1 Phase1。エンドポイント仕様: doc/DD/DD-034/rdb-api-notes.md

.DESCRIPTION
  1) /search/search?q=search.html を size=100 でページングし systemId を全件収集
  2) /search/search?q=detail.html&systemId=<id> で各詳細HTMLを取得し outputs/rdb/html/<id>.html に保存
  既存ファイルはスキップ（再開可能）。逐次＋間隔アクセスでサーバ負荷に配慮。

.PARAMETER Max
  取得する研究者数の上限（0=全件）。動作確認用に少数だけ回すときに指定。
.PARAMETER IntervalMs
  詳細取得のリクエスト間隔(ミリ秒)。既定1200。
.PARAMETER Force
  既存キャッシュを無視して再取得する。
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/rdb_fetch.ps1 -Max 5
  powershell -ExecutionPolicy Bypass -File scripts/rdb_fetch.ps1
#>
[CmdletBinding()]
param(
  [int]$Max = 0,
  [int]$IntervalMs = 1200,
  [switch]$Force
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Base    = 'https://rdb.eva.saitama-u.ac.jp/search/search'
$UA      = 'Mozilla/5.0 (compatible; SaitamaRDB-research/1.0; DD-034)'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$OutDir  = Join-Path $RepoRoot 'outputs/rdb'
$HtmlDir = Join-Path $OutDir 'html'
$IdsFile = Join-Path $OutDir 'systemids.txt'
New-Item -ItemType Directory -Force -Path $HtmlDir | Out-Null

function Invoke-Get([string]$Url, [string]$OutFile) {
  for ($try = 1; $try -le 3; $try++) {
    try {
      if ($OutFile) {
        Invoke-WebRequest -Uri $Url -UseBasicParsing -UserAgent $UA -TimeoutSec 60 -OutFile $OutFile
        return $null
      } else {
        return (Invoke-WebRequest -Uri $Url -UseBasicParsing -UserAgent $UA -TimeoutSec 60).Content
      }
    } catch {
      if ($try -eq 3) { throw }
      Start-Sleep -Seconds (2 * $try)
    }
  }
}

# ---- 1) systemId 列挙 ----
Write-Host '[1/2] systemId を列挙中...' -ForegroundColor Cyan
$ids = New-Object System.Collections.Generic.List[string]
$seen = New-Object System.Collections.Generic.HashSet[string]
$size = 100
for ($page = 1; $page -le 50; $page++) {
  $url = "$Base`?q=search.html&typeSearch=mFreeword&keyword=&type=s&lang=ja&st=researcher&page=$page&size=$size"
  $html = Invoke-Get $url $null
  $matches = [regex]::Matches($html, 'systemId=([a-fA-F0-9]{16,})')
  $newOnPage = 0
  foreach ($m in $matches) {
    $id = $m.Groups[1].Value
    if ($seen.Add($id)) { $ids.Add($id); $newOnPage++ }
  }
  Write-Host ("  page {0}: +{1} 件 (累計 {2})" -f $page, $newOnPage, $ids.Count)
  if ($matches.Count -lt $size) { break }   # 最終ページ
  Start-Sleep -Milliseconds 400
}
Set-Content -Path $IdsFile -Value $ids -Encoding ASCII
Write-Host ("  => 全 {0} 名の systemId を {1} に保存" -f $ids.Count, $IdsFile) -ForegroundColor Green

# ---- 2) 詳細HTML取得 ----
$targets = if ($Max -gt 0) { $ids | Select-Object -First $Max } else { $ids }
Write-Host ("[2/2] 詳細HTML取得: {0} 件 (間隔 {1}ms)" -f @($targets).Count, $IntervalMs) -ForegroundColor Cyan
$done = 0; $skip = 0; $fail = 0; $i = 0
foreach ($id in $targets) {
  $i++
  $out = Join-Path $HtmlDir "$id.html"
  if ((-not $Force) -and (Test-Path $out) -and ((Get-Item $out).Length -gt 2000)) {
    $skip++; continue
  }
  $url = "$Base`?q=detail.html&systemId=$id&lang=ja&st=researcher"
  try {
    Invoke-Get $url $out | Out-Null
    if ((Get-Item $out).Length -lt 2000) { throw "response too small" }
    $done++
    if ($i % 25 -eq 0) { Write-Host ("  {0}/{1} 取得済 (skip {2}, fail {3})" -f $i, @($targets).Count, $skip, $fail) }
  } catch {
    $fail++
    Write-Warning ("取得失敗 {0}: {1}" -f $id, $_.Exception.Message)
    if (Test-Path $out) { Remove-Item $out -Force }
  }
  Start-Sleep -Milliseconds $IntervalMs
}
Write-Host ("完了: 取得 {0} / スキップ {1} / 失敗 {2} / 合計 {3}" -f $done, $skip, $fail, @($targets).Count) -ForegroundColor Green
Write-Host ("キャッシュ先: {0}" -f $HtmlDir)
