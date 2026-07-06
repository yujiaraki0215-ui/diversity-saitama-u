<#
.SYNOPSIS
  LLM精読の結果(keep-list.txt)を classification-full.json に反映し classification-reviewed.json を出力する。DD-034-1 精度向上。
.DESCRIPTION
  keep-list.txt に載る氏名のみ isDs=true とし、他は false に上書き（辞書ベース自動判定を人手精読で補正）。
  氏名の不一致(キャッシュに無い名前)を検出して警告する。
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/rdb_review_apply.ps1
#>
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$RepoRoot=Split-Path -Parent $PSScriptRoot
$OutDir=Join-Path $RepoRoot 'outputs/rdb'
$keepFile=Join-Path $OutDir 'keep-list.txt'
$inJson=Join-Path $OutDir 'classification-full.json'
$outJson=Join-Path $OutDir 'classification-reviewed.json'
$outCsv=Join-Path $OutDir 'classification-reviewed.csv'

$keep = @(Get-Content -Path $keepFile -Encoding UTF8 | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$keepSet = New-Object System.Collections.Generic.HashSet[string]
foreach($k in $keep){ [void]$keepSet.Add($k) }
Write-Host ("KEEP指定: {0} 名" -f $keepSet.Count) -ForegroundColor Cyan

$cls = Get-Content -Raw -Encoding UTF8 $inJson | ConvertFrom-Json
$names = New-Object System.Collections.Generic.HashSet[string]
foreach($r in $cls){ [void]$names.Add($r.name) }

# 氏名不一致の検出
$missing = @($keep | Where-Object { -not $names.Contains($_) })
if($missing.Count -gt 0){
  Write-Warning ("キャッシュに見つからないKEEP氏名 {0} 件:" -f $missing.Count)
  $missing | ForEach-Object { Write-Warning ("  - [{0}]" -f $_) }
}

# 反映
$kept=0
foreach($r in $cls){
  $isKeep = $keepSet.Contains($r.name)
  $r.isDs = $isKeep
  $r | Add-Member -NotePropertyName reviewed -NotePropertyValue $true -Force
  if($isKeep){ $kept++ }
}
[IO.File]::WriteAllText($outJson, ($cls | ConvertTo-Json -Depth 6), (New-Object Text.UTF8Encoding($false)))

# CSV
$lines=@('name,affiliation,primaryLayer,layers,layerScore,relSum,dsScore,isDs')
foreach($o in ($cls | Where-Object { $_.isDs } | Sort-Object dsScore -Descending)){
  $lines += ('"{0}","{1}",{2},{3},{4},{5},{6},{7}' -f $o.name,($o.affiliation -replace '"',''),$o.primaryLayer,($o.layers -join '|'),$o.layerScore,$o.relSum,$o.dsScore,$o.isDs)
}
[IO.File]::WriteAllText($outCsv, ($lines -join "`r`n"), (New-Object Text.UTF8Encoding($true)))

Write-Host ("反映完了: DS該当 {0} 名 (精読前 自動{1}名) → {2}" -f $kept, (@($cls|Where-Object{$_.reviewed}).Count), $outJson) -ForegroundColor Green
$ds=@($cls|Where-Object{$_.isDs})
Write-Host "主層別:"; $ds | Group-Object primaryLayer | Sort-Object Count -Descending | ForEach-Object { "  {0}: {1}" -f $_.Name,$_.Count }
