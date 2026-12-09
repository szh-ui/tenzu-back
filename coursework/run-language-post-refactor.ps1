param([switch]$Comprehensive, [string]$ExistingRun)
$ErrorActionPreference='Stop'
$OutputEncoding=[Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding=$OutputEncoding
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $repo
& (Join-Path $PSScriptRoot 'Initialize-TestEnvironment.ps1')
$ci=if($env:GIT_CONFIG_COUNT){[int]$env:GIT_CONFIG_COUNT}else{0}
Set-Item -LiteralPath "Env:GIT_CONFIG_KEY_$ci" -Value 'safe.directory'
Set-Item -LiteralPath "Env:GIT_CONFIG_VALUE_$ci" -Value $repo.Replace('\','/')
$env:GIT_CONFIG_COUNT=($ci+1).ToString()
$head=(& git --no-optional-locks rev-parse HEAD|Out-String).Trim()
$branch=(& git --no-optional-locks branch --show-current|Out-String).Trim()
if($branch -ne 'coursework/contract-driven-refactor' -or $head -ne '566b4d99ebb58a51aaaf7615443d98b1bb3fe139'){throw 'Unexpected checkout branch or HEAD.'}
$changed=@(& git --no-optional-locks diff --name-only HEAD -- src)
$untracked=@(& git --no-optional-locks ls-files --others --exclude-standard -- src)
if(($changed -join ',') -ne 'src/system/api.py,src/system/serializers.py,src/system/services.py' -or ($untracked -join ',') -ne 'src/system/language_info.py'){throw 'Source changes do not match the approved four-file scope.'}
$docker=(Get-Command docker.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
if(!(Test-Path -LiteralPath $docker -PathType Leaf)){throw 'Expected local Docker executable unavailable.'}
$ctx=(& $docker context show|Out-String).Trim()
$pipe=(& $docker context inspect $ctx --format '{{(index .Endpoints "docker").Host}}'|Out-String).Trim()
if($ctx -ne 'desktop-linux' -or $pipe -ne 'npipe:////./pipe/dockerDesktopLinuxEngine'){throw 'Refusing non-local Docker context.'}
$dev=(& $docker --context $ctx image inspect 'tenzu-cw-baseline-20261207t031852z-aa5145ff-test:latest' --format '{{.Id}}'|Out-String).Trim()
$pg=(& $docker --context $ctx image inspect 'public.ecr.aws/docker/library/postgres@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9' --format '{{.Id}}'|Out-String).Trim()
if($dev -ne 'sha256:d6af96b573d067ef8107c25fecdb995848ce5cc957205a184fa54f2b05144d9c' -or $pg -ne 'sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9'){throw 'Previously verified exact images are not present.'}
if(!(Test-Path -LiteralPath '.\src\scripts\node_modules' -PathType Container) -or !(Test-Path -LiteralPath '.\src\locale\en_US\LC_MESSAGES\django.mo' -PathType Leaf)){throw 'Previous dependency/translation setup missing. No installation or deletion performed.'}
$relative='coursework/evidence/03-refactor/post-runs'
if($Comprehensive){
    if($ExistingRun -notmatch '^\d{8}T\d{6}Z-[a-f0-9]{8}$'){throw 'Known targeted run identifier required.'}
    $id=$ExistingRun
}else{
    if($ExistingRun){throw 'Targeted run always creates fresh evidence.'}
    $id=[DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')+'-'+([guid]::NewGuid().ToString('N').Substring(0,8))
}
$runRel="$relative/$id"
$runPath=Join-Path $repo $runRel
$project='tenzu-cw-post-'+$id.ToLowerInvariant()
$containerPath="/repo/$runRel"
$compose=@('--context',$ctx,'compose','-f','coursework/compose.test.ecr.yaml','-f','coursework/compose.test.reuse-image.yaml','-p',$project)
$run=@('run','--pull','never','--rm','-T','-e','PYTHONDONTWRITEBYTECODE=1')
$PSNativeCommandUseErrorActionPreference=$false

function Save-New([string]$Leaf,[string]$Text){
    $path=Join-Path $runPath $Leaf
    $h=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try{$bytes=[Text.UTF8Encoding]::new($false).GetBytes($Text+[Environment]::NewLine);$h.Write($bytes,0,$bytes.Length)}finally{$h.Dispose()}
}
function Run-Container([string]$Label,[string[]]$Arguments,[switch]$AllowFailure){
    $name="$Label.txt"
    Save-New $name ("Command: docker "+($Arguments -join ' '))
    Write-Host "START $Label"
    & $docker @Arguments 2>&1 | ForEach-Object { $_.ToString() } | Add-Content -LiteralPath (Join-Path $runPath $name) -Encoding utf8
    $rc=$LASTEXITCODE
    "$Label exit=$rc" | Add-Content -LiteralPath $summary -Encoding utf8
    "Exit code: $rc" | Add-Content -LiteralPath (Join-Path $runPath $name) -Encoding utf8
    Write-Host "END $Label exit=$rc"
    if($rc -ne 0 -and !$AllowFailure){throw "$Label failed (exit=$rc)."}
    return $rc
}
function Record-JUnit([string]$Name,[switch]$RequirePassing){
    $path=Join-Path $runPath $Name
    if(!(Test-Path -LiteralPath $path -PathType Leaf)){
        "$Name absent" | Add-Content -LiteralPath $summary -Encoding utf8
        if($RequirePassing){throw "$Name absent."}
        return
    }
    [xml]$xml=Get-Content -Raw -LiteralPath $path
    $tests=0;$failures=0;$errors=0;$skips=0
    foreach($suite in $xml.SelectNodes('/testsuites/testsuite | /testsuite')){
        $tests+=[int]$suite.tests;$failures+=[int]$suite.failures;$errors+=[int]$suite.errors;$skips+=[int]$suite.skipped
    }
    $passed=$tests-$failures-$errors-$skips
    $line="$Name tests=$tests passed=$passed failures=$failures errors=$errors skipped=$skips"
    $line | Add-Content -LiteralPath $summary -Encoding utf8
    Write-Host $line
    if($RequirePassing -and ($failures -ne 0 -or $errors -ne 0 -or !$passed)){throw "No passing proof in $Name."}
}
function Capture-Json([string]$Label,[string]$Helper){
    $errPath=Join-Path $runPath "$Label.stderr.txt"
    if(Test-Path -LiteralPath $errPath){throw "Existing $Label capture; refusing overwrite."}
    $arguments=$compose+$run+@('--no-deps','test','python',$Helper)
    Write-Host "START $Label"
    $stdout=(& $docker @arguments 2> $errPath | Out-String)
    $rc=$LASTEXITCODE
    "$Label exit=$rc" | Add-Content -LiteralPath $summary -Encoding utf8
    Save-New "$Label.run.txt" ("Command: docker "+($arguments -join ' ')+[Environment]::NewLine+"Exit: $rc")
    if($rc -ne 0){Save-New "$Label.failed-stdout.txt" $stdout;throw "$Label capture failed."}
    $null=$stdout|ConvertFrom-Json -AsHashtable
    Save-New "$Label.json" $stdout.TrimEnd()
    Write-Host "END $Label exit=$rc"
}
if(-not $Comprehensive){
    if(Test-Path -LiteralPath $runPath){throw 'Run directory already exists.'}
    [IO.Directory]::CreateDirectory((Join-Path $runPath 'http'))|Out-Null
    $summary=Join-Path $runPath 'targeted-run.txt'
    Save-New 'targeted-run.txt' "Run: $id; project: $project; source base: $head; dev image: $dev; PostgreSQL image: $pg; UTC: $([DateTime]::UtcNow.ToString('o'))"
    foreach($name in @('api.py','services.py','serializers.py','language_info.py')){
        "SHA256 src/system/$($name): $((Get-FileHash -LiteralPath (Join-Path 'src/system' $name)).Hash.ToLowerInvariant())" | Add-Content -LiteralPath $summary -Encoding utf8
    }
    try {
        $null=Run-Container 'compose-config' ($compose+@('config','--quiet'))
        $null=Run-Container 'upstream-system-tests' ($compose+$run+@('test','pytest','-n','0','-o','cache_dir=/tmp/tenzu-pytest-cache','tests/system/test_api.py','tests/system/test_services.py',"--junitxml=$containerPath/upstream.xml"))
        Record-JUnit 'upstream.xml' -RequirePassing
        $null=Run-Container 'language-contract-tests' ($compose+$run+@('-e',"TENZU_COURSEWORK_SNAPSHOT_DIR=$containerPath/http",'test','pytest','-n','0','-o','cache_dir=/tmp/tenzu-pytest-cache','tests/system/test_languages_contract.py',"--junitxml=$containerPath/contract.xml"))
        Record-JUnit 'contract.xml' -RequirePassing
        Capture-Json 'socket-http' '../coursework/check-language-http.py'
        Capture-Json 'openapi-after' '../coursework/check-language-openapi.py'
        'POST_TARGETED_READY' | Add-Content -LiteralPath $summary -Encoding utf8
        "POST_TARGETED_READY $runRel"
    } catch {
        "POST_TARGETED_BLOCKED: $($_.Exception.Message)" | Add-Content -LiteralPath $summary -Encoding utf8
        Write-Host "POST_TARGETED_BLOCKED $runRel"
        exit 1
    }
}else{
    $targeted=Join-Path $runPath 'targeted-run.txt'
    if(!(Test-Path -LiteralPath $targeted) -or (Get-Content -LiteralPath $targeted -Tail 1) -ne 'POST_TARGETED_READY'){throw 'Targeted stage not available.'}
    $summary=Join-Path $runPath 'comprehensive-run.txt'
    Save-New 'comprehensive-run.txt' ("Run: $id; project: $project; dev image: $dev; UTC: $([DateTime]::UtcNow.ToString('o'))"+[Environment]::NewLine+"Default suite follows repository pytest.ini test selection; its ignore rules exclude tests/unit and tests/integration. They are attempted separately below.")
    $r1=Run-Container 'full-default-suite' ($compose+$run+@('test','pytest','-n','4','-o','cache_dir=/tmp/tenzu-pytest-cache','.',"--junitxml=$containerPath/full-default.xml")) -AllowFailure
    Record-JUnit 'full-default.xml'
    foreach($testScope in @('unit','integration')){
        $rc=Run-Container "explicit-$testScope-suite" ($compose+$run+@('test','pytest','-n','0','-o','addopts=--reuse-db --create-db --ds=tests.settings_test','-o','cache_dir=/tmp/tenzu-pytest-cache',"tests/$testScope","--junitxml=$containerPath/explicit-$testScope.xml")) -AllowFailure
        Record-JUnit "explicit-$testScope.xml"
    }
    'COMPREHENSIVE_RUN_FINISHED_WITH_RECORDED_RESULTS' | Add-Content -LiteralPath $summary -Encoding utf8
    "COMPREHENSIVE_RUN_FINISHED_WITH_RECORDED_RESULTS $runRel"
    if($r1 -ne 0){exit 1}
}
