param([switch]$RunFullSuite)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $repo
& (Join-Path $PSScriptRoot 'Initialize-TestEnvironment.ps1')
$runId = ([DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')) + '-' + ([guid]::NewGuid().ToString('N').Substring(0,8))
$runPath = "coursework/evidence/02-baseline/runs/$runId"
$containerPath = "/repo/$runPath"
New-Item -ItemType Directory -Path "$runPath/http" -ErrorAction Stop | Out-Null
$summary = "$runPath/run.txt"
$project = 'tenzu-cw-baseline-' + $runId.ToLowerInvariant()

function Run-Step {
    param([string]$Label, [string]$Program, [string[]]$Arguments)
    $log = "$runPath/$Label.txt"
    @("Program: $Program", "Arguments: $($Arguments | ConvertTo-Json -Compress)", "Working directory: $repo") |
        Set-Content -LiteralPath $log -Encoding utf8
    "Step $Label is running."
    & $Program @Arguments 2>&1 | Tee-Object -FilePath $log -Append
    $code = $LASTEXITCODE
    "Exit code: $code" | Add-Content -LiteralPath $log -Encoding utf8
    "$Label exit=$code" | Add-Content -LiteralPath $summary -Encoding utf8
    if ($code -ne 0) { throw "Step $Label failed (exit $code). Evidence: $log" }
}

function Record-ReportCounts {
    param([string]$File)
    [xml]$report = Get-Content -Raw -LiteralPath "$runPath/$File"
    $suites = $report.SelectNodes('/testsuites/testsuite | /testsuite')
    if ($suites.Count -lt 1) { throw "No suites in $File" }
    $testCount = 0; $failureCount = 0; $errorCount = 0; $skipCount = 0
    foreach ($suite in $suites) {
        $testCount += [int]$suite.tests
        $failureCount += [int]$suite.failures
        $errorCount += [int]$suite.errors
        $skipCount += [int]$suite.skipped
    }
    $passed = $testCount - $failureCount - $errorCount - $skipCount
    "$File tests=$testCount passed=$passed failures=$failureCount errors=$errorCount skipped=$skipCount" |
        Add-Content -LiteralPath $summary -Encoding utf8
    if ($passed -lt 1 -or $failureCount -ne 0 -or $errorCount -ne 0) { throw "No successful baseline in $File" }
}

@("Repository: $repo", "Recorded UTC: $([DateTime]::UtcNow.ToString('o'))", "Compose project: $project", "Image route: pinned Docker Official Images from AWS ECR Public; see ecr-image-provenance.json") |
    Set-Content -LiteralPath $summary -Encoding utf8
try {
    Run-Step 'head' 'git' @('rev-parse','HEAD')
    Run-Step 'branch' 'git' @('branch','--show-current')
    Run-Step 'git-status' 'git' @('--no-optional-locks','status','--short','--branch')
    Run-Step 'business-code-unchanged' 'git' @('diff','--exit-code','97e8d271e4787b156a30fd674a5b1052c57a1d7e','--','src/system','src/users/admin.py','src/commons/i18n','src/commons/utils/enum.py','src/base/serializers','src/configurations')
    $dockerPath = (Get-Command docker.exe -ErrorAction SilentlyContinue).Source
    if (-not $dockerPath) { throw 'docker.exe was not found on this session PATH.' }
    $context = (& $dockerPath context show | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or -not $context) { throw 'Could not resolve the Docker context.' }
    $endpoint = (& $dockerPath context inspect $context --format '{{(index .Endpoints "docker").Host}}' | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $endpoint -notmatch '^npipe://') {
        throw "Choose a local Docker Desktop context. Inspected context: $context"
    }
    $dockerArgs = @('--context',$context)
    Run-Step 'docker-version' $dockerPath ($dockerArgs + @('version'))
    $composeArgs = $dockerArgs + @('compose','-f','coursework/compose.test.ecr.yaml','-p',$project)
    Run-Step 'compose-config' $dockerPath ($composeArgs + @('config','--quiet'))
    Run-Step 'build' $dockerPath ($composeArgs + @('build','test'))
    Run-Step 'test-environment' $dockerPath ($composeArgs + @('run','--rm','test','sh','-ec','python --version && python -m django --version && node --version && npm --version && cd scripts && npm ci && cd .. && python manage.py compilemessages --settings=tests.settings_test'))
    Run-Step 'upstream-system-tests' $dockerPath ($composeArgs + @('run','--rm','test','pytest','-n','0','tests/system/test_api.py','tests/system/test_services.py', "--junitxml=$containerPath/upstream.xml"))
    Record-ReportCounts 'upstream.xml'
    Run-Step 'language-contract-tests' $dockerPath ($composeArgs + @('run','--rm','-e',"TENZU_COURSEWORK_SNAPSHOT_DIR=$containerPath/http",'test','pytest','-n','0','tests/system/test_languages_contract.py',"--junitxml=$containerPath/contract.xml"))
    Record-ReportCounts 'contract.xml'
    foreach ($scenario in @('list-languages','no-languages','unmatched-default','other-scripts','unsupported-method')) {
        if (-not (Test-Path -LiteralPath "$runPath/http/$scenario.json" -PathType Leaf)) {
            throw "Missing real response snapshot $scenario"
        }
    }
    if ($RunFullSuite) {
        Run-Step 'full-suite' $dockerPath ($composeArgs + @('run','--rm','test','pytest','-n','0','.',"--junitxml=$containerPath/full.xml"))
        Record-ReportCounts 'full.xml'
    }
    'BASELINE_READY' | Add-Content -LiteralPath $summary -Encoding utf8
    "Django test-client baseline saved in $runPath."
} catch {
    "BASELINE_BLOCKED: $($_.Exception.Message)" | Add-Content -LiteralPath $summary -Encoding utf8
    Write-Output "Baseline blocked. Evidence: $summary"
    exit 1
}
