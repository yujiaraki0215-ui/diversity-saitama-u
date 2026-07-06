<#
.SYNOPSIS
  精読確定81名(classification-reviewed.json)＋研究テーマ(themes.tsv)を結合し、Excel名簿を出力する。DD-034-1。
.DESCRIPTION
  出力: doc/DD/DD-034/researcher-roster.xlsx （Excel COM）。COMが無ければ researcher-roster.xls (HTML表) にフォールバック。
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/rdb_roster_xlsx.ps1
#>
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$RepoRoot=Split-Path -Parent $PSScriptRoot
$OutDir=Join-Path $RepoRoot 'outputs/rdb'
$cls=Get-Content -Raw -Encoding UTF8 (Join-Path $OutDir 'classification-reviewed.json')|ConvertFrom-Json
$byName=@{}; foreach($r in $cls){ $byName[$r.name]=$r }

# themes.tsv（表示順＝人→社会→自然、各スコア降順）
$themeLines = Get-Content -Path (Join-Path $OutDir 'themes.tsv') -Encoding UTF8 | Where-Object { $_.Trim() }
$rows=@(); $n=0; $missing=@()
foreach($line in $themeLines){
  $parts = $line -split "`t",2
  $name=$parts[0].Trim(); $theme=if($parts.Count -ge 2){$parts[1].Trim()}else{''}
  $r=$byName[$name]
  if(-not $r){ $missing+=$name; continue }
  $n++
  $rows += [pscustomobject]@{
    'No.'      = $n
    '主層'     = $r.primaryLayer
    '氏名'     = $name
    '所属'     = ($r.affiliation -split ' / ')[0]
    '研究テーマ' = $theme
    '該当層'   = ($r.layers -join '・')
    '関係軸'   = $r.relSum
    '該当度'   = $r.dsScore
    'RDBページ' = "https://rdb.eva.saitama-u.ac.jp/search/detail.html?systemId=$($r.systemId)&lang=ja"
  }
}
if($missing.Count){ Write-Warning ("themes.tsv の未一致 {0} 件: {1}" -f $missing.Count, ($missing -join ', ')) }
Write-Host ("名簿行数: {0}" -f $rows.Count) -ForegroundColor Cyan

$headers=@('No.','主層','氏名','所属','研究テーマ','該当層','関係軸','該当度','RDBページ')
$widths =@(5,6,14,30,44,11,7,7,34)
$xlsxPath=Join-Path $RepoRoot 'doc/DD/DD-034/researcher-roster.xlsx'

function Export-ViaCom {
  $xl=New-Object -ComObject Excel.Application
  try{
    $xl.Visible=$false; $xl.DisplayAlerts=$false
    $wb=$xl.Workbooks.Add()
    $ws=$wb.Worksheets.Item(1); $ws.Name='ダイバーシティ科学81名'
    for($c=0;$c -lt $headers.Count;$c++){ $ws.Cells.Item(1,$c+1).Value2=$headers[$c] }
    $ri=2
    foreach($row in $rows){
      for($c=0;$c -lt $headers.Count;$c++){ $ws.Cells.Item($ri,$c+1).Value2=[string]$row.($headers[$c]) }
      $ws.Cells.Item($ri,7).Value2=[int]$row.'関係軸'; $ws.Cells.Item($ri,8).Value2=[int]$row.'該当度'; $ws.Cells.Item($ri,1).Value2=[int]$row.'No.'
      $ri++
    }
    $hdr=$ws.Range('A1','I1'); $hdr.Font.Bold=$true; $hdr.Interior.Color=15921906; $hdr.HorizontalAlignment=-4108
    for($c=0;$c -lt $widths.Count;$c++){ $ws.Columns.Item($c+1).ColumnWidth=$widths[$c] }
    $ws.Columns.Item(5).WrapText=$true
    $used=$ws.Range('A1',"I$($rows.Count+1)"); $used.Borders.LineStyle=1; $used.AutoFilter() | Out-Null
    [void]$ws.Range('A2').Select(); $xl.ActiveWindow.FreezePanes=$true
    if(Test-Path $xlsxPath){ Remove-Item $xlsxPath -Force }
    $wb.SaveAs($xlsxPath,51)
    $wb.Close($false); $xl.Quit()
  } finally {
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($xl) | Out-Null
    [GC]::Collect(); [GC]::WaitForPendingFinalizers()
  }
  return $xlsxPath
}

function Export-ViaHtml {
  $xlsPath=Join-Path $RepoRoot 'doc/DD/DD-034/researcher-roster.xls'
  $sb=New-Object System.Text.StringBuilder
  [void]$sb.Append('<html xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta charset="UTF-8"></head><body><table border="1">')
  [void]$sb.Append('<tr>'); foreach($h in $headers){ [void]$sb.Append("<th>$h</th>") }; [void]$sb.Append('</tr>')
  foreach($row in $rows){
    [void]$sb.Append('<tr>')
    foreach($h in $headers){ $v=[string]$row.$h -replace '&','&amp;' -replace '<','&lt;' -replace '>','&gt;'; [void]$sb.Append("<td>$v</td>") }
    [void]$sb.Append('</tr>')
  }
  [void]$sb.Append('</table></body></html>')
  [IO.File]::WriteAllText($xlsPath,$sb.ToString(),(New-Object Text.UTF8Encoding($true)))
  return $xlsPath
}

try{
  $out=Export-ViaCom
  Write-Host ("Excel出力(COM): {0}" -f $out) -ForegroundColor Green
}catch{
  Write-Warning ("Excel COM 使用不可: {0}" -f $_.Exception.Message)
  $out=Export-ViaHtml
  Write-Host ("Excel出力(HTML .xls フォールバック): {0}" -f $out) -ForegroundColor Yellow
}
