# Run from project root in Windows PowerShell with desktop Excel installed.
$ErrorActionPreference = 'Stop'
$xl = New-Object -ComObject Excel.Application
$xl.DisplayAlerts = $false
try {
  $book = $xl.Workbooks.Open((Resolve-Path Olist-Management.xlsx).Path)
  $src = (Resolve-Path reports/periods.csv).Path
  $m = Get-Content bi/Periods.pq -Raw
  $book.Queries.Add('StatePeriod', $m.Replace('__CSV__',$src)) | Out-Null
  $s = $book.Worksheets.Item('Source')
  $feed = $book.Worksheets.Add()
  $feed.Name = 'Query'
  $conn = 'OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=StatePeriod;Extended Properties=""'
  $tbl = $feed.ListObjects.Add(0,$conn,$true,1,$feed.Range('A1'))
  $qt=$tbl.QueryTable
  $qt.CommandType=2
  $qt.CommandText='SELECT * FROM [StatePeriod]'
  $qt.Refresh($false) | Out-Null
  if($tbl.ListRows.Count -ne 556){throw 'Snapshot shape changed. Rebuild and reconcile first.'}
  $s.Range('B6:J561').Value2=$tbl.DataBodyRange.Value2
  $pt=$book.Worksheets.Item('Pivot').PivotTables(1)
  $pt.RefreshTable() | Out-Null
  $book.Worksheets.Item("Pivot").Activate()
  $pt.TableRange1.Select() | Out-Null
  $chart=$book.Charts.Add()
  $chart.SetSourceData($pt.TableRange1)
  $chart.ChartType=51
  if(!$chart.PivotLayout){throw 'Expected a native PivotChart'}
  $chart.Name='State PivotChart'
  $xl.CalculateFull()
  if($book.Worksheets.Item('Control').Range('H18:H22').Value2 -contains 'FAIL'){throw 'Control mismatch'}
  $book.SaveAs((Join-Path $pwd 'Olist-Refreshed.xlsx'),51)
} finally {
  if($book){$book.Close($false)}
  $xl.Quit()
}
