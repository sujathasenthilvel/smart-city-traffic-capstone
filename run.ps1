param(
 [ValidateSet('pipeline','analysis','tests','cli','train','simulate','recommend','api','reports','powerbi','tracking')][string]$Task='pipeline',
 [Parameter(ValueFromRemainingArguments=$true)][string[]]$TaskArguments
)
$ErrorActionPreference='Stop'
$projectPython=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if(-not (Test-Path $projectPython)){
 $pythonCommand=Get-Command python -ErrorAction SilentlyContinue
 if(-not $pythonCommand){throw 'Create .venv and install requirements-lock.txt; see README.md.'}
 $projectPython=$pythonCommand.Source
}
$taskScripts=@{pipeline='capstone_part2/pipeline.py';analysis='part1_data_analytics/analyse.py';cli='capstone_part2/mini_app.py';train='capstone_part3/train.py';simulate='capstone_part3/simulate.py';recommend='capstone_part3/recommend.py';api='capstone_part3/serve.py';reports='reports/build_reports.py';powerbi='part1_data_analytics/powerbi/build_project.py';tracking='capstone_part3/tracking.py'}
Push-Location $PSScriptRoot
try {
 if($Task -eq 'tests'){& $projectPython -m unittest discover -s tests -v}
 else {& $projectPython $taskScripts[$Task] @TaskArguments}
 $projectExitCode=$LASTEXITCODE
} finally {Pop-Location}
exit $projectExitCode
