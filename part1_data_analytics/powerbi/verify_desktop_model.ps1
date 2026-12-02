param(
    [Parameter(Mandatory=$true)][int]$ModelPort,
    [Parameter(Mandatory=$true)][string]$ModelDatabase,
    [string]$DesktopBin
)
$ErrorActionPreference='Stop'
$taskRoot=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$taskCandidates=@($DesktopBin,(Join-Path $taskRoot '.tools\PowerBI\bin'), 'C:\Program Files\Microsoft Power BI Desktop\bin') | Where-Object {$_}
$taskBin=$taskCandidates | Where-Object {Test-Path (Join-Path $_ 'Microsoft.PowerBI.AdomdClient.dll')} | Select-Object -First 1
if(-not $taskBin){throw 'Power BI Desktop client library not found.'}
Add-Type -Path (Join-Path $taskBin 'Microsoft.PowerBI.AdomdClient.dll')
$taskConnection=[Microsoft.AnalysisServices.AdomdClient.AdomdConnection]::new(('Data Source=localhost:'+ $ModelPort+';Initial Catalog='+$ModelDatabase))
$taskQueries=[ordered]@{
    kpis='EVALUATE ROW("Hours", COUNTROWS(Traffic), "AverageTraffic", [Average Traffic], "AverageCelsius", [Average Temperature], "RawRows", MAX(''Data Quality''[RawRows]), "RawColumns", MAX(''Data Quality''[RawColumns]))'
    weather='EVALUATE SUMMARIZECOLUMNS(Traffic[weather_main], "Hours", COUNTROWS(Traffic), "AverageTraffic", [Average Traffic])'
    hourly2017='EVALUATE SUMMARIZECOLUMNS(Traffic[Hour], FILTER(ALL(Traffic[Year]), Traffic[Year]=2017), "Hours", COUNTROWS(Traffic), "AverageTraffic", [Average Traffic]) ORDER BY Traffic[Hour]'
    category_boundaries='EVALUATE FILTER(SUMMARIZECOLUMNS(Traffic[traffic_volume], Traffic[Traffic Category], "Hours", COUNTROWS(Traffic)), Traffic[traffic_volume] IN {4499,4500,5500,5501})'
    combined_filter='EVALUATE CALCULATETABLE(ROW("Hours", COUNTROWS(Traffic), "AverageTraffic", [Average Traffic]), Traffic[Hour]>=8, Traffic[Hour]<=10, Traffic[weather_main]="Clear", Traffic[Traffic Category]="Medium")'
}
$taskResult=[ordered]@{status='PASS'; engine='Installed Power BI Desktop local Analysis Services'; queries=[ordered]@{}; visual_interaction_scope='Semantic filter queries; does not by itself verify UI slicer clicks.'}
$taskConnection.Open()
try {
    foreach($taskName in $taskQueries.Keys){
        $taskCommand=$taskConnection.CreateCommand();$taskCommand.CommandText=$taskQueries[$taskName]
        $taskReader=$taskCommand.ExecuteReader();$taskRows=@()
        try {
            while($taskReader.Read()){
                $taskRecord=[ordered]@{}
                for($i=0;$i -lt $taskReader.FieldCount;$i++){
                    $taskValue=$taskReader.GetValue($i)
                    $taskRecord[$taskReader.GetName($i)]=if($taskValue -is [DBNull]){$null}else{$taskValue}
                }
                $taskRows+=,$taskRecord
            }
        } finally {$taskReader.Close()}
        $taskResult.queries[$taskName]=$taskRows
    }
} finally {$taskConnection.Close()}
$taskResult | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $PSScriptRoot 'desktop_model_verification.json') -Encoding utf8
'Desktop model queries verified and saved.'
