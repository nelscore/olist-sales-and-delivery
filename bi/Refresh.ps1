# Windows PowerShell, licensed Excel Desktop. Regenerate a disposable copy.
param([string]$CsvPath='reports/periods.csv')
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$out=Join-Path $pwd 'Olist-Refreshed.xlsx'
if(Test-Path $out){throw "Move the previous $out before running again."}
$xl=New-Object -ComObject Excel.Application
$xl.DisplayAlerts=$false
try {
  $book=$xl.Workbooks.Open((Resolve-Path Olist-Management.xlsx).Path)
  $src=(Resolve-Path -LiteralPath $CsvPath).Path
  $m=(Get-Content bi/Periods.pq -Raw).Replace('__CSV__',$src)
  $book.Queries.Add('StatePeriod',$m) | Out-Null
  $feed=$book.Worksheets.Add()
  $feed.Name='Query'
  $conn='OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=StatePeriod;Extended Properties=""'
  $tbl=$feed.ListObjects.Add(0,$conn,[Type]::Missing,1,$feed.Range('A1'))
  $qt=$tbl.QueryTable
  $qt.CommandType=2
  $qt.CommandText='SELECT * FROM [StatePeriod]'
  if(!$qt.Refresh($false)){throw 'Power Query refresh cancelled'}
  $xl.CalculateUntilAsyncQueriesDone()
  if($tbl.ListRows.Count -ne 556 -or $tbl.ListColumns.Count -ne 9){throw 'Expected 556 x 9'}
  $source=$book.Worksheets.Item('Source')
  $cells=$tbl.DataBodyRange.Value2
  $reference=$source.Range('B6:J561').Value2
  foreach($i in 1..556){
    foreach($j in 1..9){
      $actual=$cells[$i,$j]
      $expected=$reference[$i,$j]
      if($j -le 2){$ok=([string]$actual -ceq [string]$expected)}
      else{$ok=($null -ne $actual -and [Math]::Abs([double]$actual - [double]$expected) -lt 0.000001)}
      if(!$ok){throw "Power Query differs from workbook row $i column $j"}
    }
  }
  $source.Range('B6:J561').Value2=$cells
  $pivot=$book.Worksheets.Item('Pivot')
  $pt=$pivot.PivotTables(1)
  if(!$pt.RefreshTable()){throw 'Pivot refresh failed'}
  $sheet=$book.Worksheets.Add()
  $sheet.Name='State GMV'
  # A separate source cache keeps the four management measures out of the GMV series.
  $cache=$book.PivotCaches().Create(1,"Source!R5C2:R561C10",5)
  $shape=$cache.CreatePivotChart($sheet.Name,51,20,20,850,395)
  $chart=$shape.Chart
  $linked=$chart.PivotLayout.PivotTable
  if(!$linked){throw 'Expected native PivotChart'}
  if(!$linked.RowFields().Count){$linked.PivotFields('State').Orientation=1}
  if(!$linked.DataFields().Count){$linked.AddDataField($linked.PivotFields('GMV'),'GMV BRL',-4157)|Out-Null}
  $chart.HasTitle=$true
  $chart.ChartTitle.Text='Brazil / state performance'
  $xl.CalculateFull()
  $control=$book.Worksheets.Item('Control')
  foreach($j in 18..22){if($control.Range("H$j").Value2 -ne 'PASS'){throw "KPI mismatch H$j"}}
  $control.Activate()
  $book.SaveAs($out,51)
  $book.Close($false)
  $book=$xl.Workbooks.Open($out,0,$true)
  $chart=$book.Worksheets.Item('State GMV').ChartObjects(1).Chart
  if(!$chart.PivotLayout.PivotTable -or $chart.SeriesCollection().Count -lt 1){throw 'Saved PivotChart missing'}
  if($book.Queries.Count -lt 1 -or $book.Worksheets.Item('Query').ListObjects(1).ListRows.Count -ne 556){throw 'Saved query missing'}
  $series=$chart.SeriesCollection(1)
  $values=@($series.Values)
  $gmv=($values|Measure-Object -Sum).Sum
  if($values.Count -ne 27 -or [math]::Abs($gmv-13220248.93) -gt 0.005){throw 'Expected 27 states and exact GMV'}
  [ordered]@{cells=5004;states=$values.Count;gmv=$gmv;excel=$xl.Version;rows=556;controls=5;pivot=$chart.PivotLayout.PivotTable.Name;series=$chart.SeriesCollection().Count;sha256=(Get-FileHash $out).Hash}|ConvertTo-Json|Set-Content -Encoding UTF8 'ExcelEvidence.json'
} finally {
  if($book){$book.Close($false)}
  $xl.Quit()
}
