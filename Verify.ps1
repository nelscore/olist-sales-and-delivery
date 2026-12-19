# Run from an extracted Olist release. No installs or policy changes.
[CmdletBinding()]
param([ValidateSet('All','Docker','Excel')] [string]$Check='All')
$ErrorActionPreference='Stop'
$project='olist'+[guid]::NewGuid().ToString('N').Substring(0,12)
$work=Join-Path ([IO.Path]::GetTempPath()) $project
$proof=Join-Path $PSScriptRoot "validation-$project"
New-Item -ItemType Directory -Path $work,$proof|Out-Null
$report=[ordered]@{run=$project;utc=[datetime]::UtcNow.ToString('o');docker='NOT RUN';excel='NOT RUN'}
function Compose {
 & docker compose -p $project -f compose.yaml @args
 if($LASTEXITCODE){throw "Compose $($args[0]) failed ($LASTEXITCODE)"}
}
function Save-Status {
 $report|ConvertTo-Json|Set-Content (Join-Path $proof 'verification.json') -Encoding UTF8
}
Push-Location $work
try {
 foreach($item in @('bi','warehouse','reports','web','proof','Dockerfile','.dockerignore','compose.yaml','platform.txt','refresh.sh','Olist-Management.xlsx')){
  Copy-Item -LiteralPath (Join-Path $PSScriptRoot $item) -Destination $work -Recurse
 }
 $report.workbook=(Get-FileHash Olist-Management.xlsx).Hash
 $report.periods=(Get-FileHash reports/periods.csv).Hash
 if($Check -ne 'Docker'){
  $report.excel='BLOCKED'
  try{
   if($env:OS -ne 'Windows_NT' -or ![type]::GetTypeFromProgID('Excel.Application')){throw 'Windows Excel Desktop required'}
   $report.excel='FAILED'
   Copy-Item reports/periods.csv -Destination $proof
   & ./bi/Refresh.ps1 -CsvPath (Join-Path $proof 'periods.csv')
   $native=Get-Content ExcelEvidence.json -Raw|ConvertFrom-Json
   if($native.sha256 -ne (Get-FileHash Olist-Refreshed.xlsx).Hash -or $native.controls -ne 5 -or $native.series -lt 1 -or $native.rows -ne 556){throw 'Excel evidence mismatch'}
   # Preserve the CSV path that Excel embedded in the saved query.
   Copy-Item ExcelEvidence.json,Olist-Refreshed.xlsx -Destination $proof
   $report.excel='PASS'
  }catch{Write-Warning $_.Exception.Message}
  Save-Status
 }
 if($Check -ne 'Excel'){
  $report.docker='BLOCKED'
  $old=$env:DB_PASSWORD
  $started=$false
  try{
   $env:DB_PASSWORD=[guid]::NewGuid().ToString('N')
   if($env:DOCKER_HOST -or $env:COMPOSE_FILE){throw 'Use a local Docker context with no environment overrides'}
   $endpoint=& docker context inspect --format '{{.Endpoints.docker.Host}}'
   if($LASTEXITCODE -or $endpoint -notmatch '^(unix|npipe)://'){throw 'Use a local Docker engine'}
   $version=& docker version --format '{{.Server.Version}}'
   if($LASTEXITCODE -or !$version){throw 'Docker daemon unavailable'}
   $report.engine=$version
   $report.docker='FAILED'
   [IO.File]::WriteAllText((Join-Path $work 'refresh.sh'),(Get-Content refresh.sh -Raw).Replace("`r`n","`n"))
   Compose config --quiet
   $started=$true
   Compose build refresh
   $runArgs=@("run","--rm")
   if($IsLinux){$runArgs+=@("--user","$(id -u):$(id -g)")}
   Compose @runArgs refresh
   Compose @runArgs refresh python warehouse/load.py raw
   Compose up -d dashboard
   $uri='http://127.0.0.1:8080'
   for($i=0;$i -lt 10;$i++){
    try{Invoke-WebRequest "$uri/data.json" -UseBasicParsing -TimeoutSec 8 -OutFile served.json;break}
    catch{if($i -eq 9){throw};Start-Sleep 2}
   }
   $report.served=(Get-FileHash served.json).Hash
   if($report.served -ne (Get-FileHash web/data.json).Hash){throw 'Served payload mismatch'}
   if((Invoke-WebRequest "$uri/" -UseBasicParsing -TimeoutSec 8).Content -notmatch 'Olist'){throw 'Dashboard missing'}
   $report.docker='PASS'
  }catch{Write-Warning $_.Exception.Message}
  finally{
   if($started){try{Compose down -v}catch{$report.cleanup='FAILED';Write-Warning $_.Exception.Message}}
   $env:DB_PASSWORD=$old
  }
 }
} finally{
 Pop-Location
 Save-Status
 Write-Host "Evidence in $proof"
 Get-Content (Join-Path $proof 'verification.json')
 Remove-Item -LiteralPath $work -Recurse -Force
}
if(@($report.Values) -match '^(BLOCKED|FAILED)$'){exit 1}
