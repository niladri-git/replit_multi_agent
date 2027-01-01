$BaseUrl = "http://localhost:8000"

function Test-AgentWorkflow {
    param (
        [string]$TestName,
        [string]$Question
    )

    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host "TEST: $TestName" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan

    $body = @{
        question = $Question
    } | ConvertTo-Json

    try {
        $result = Invoke-RestMethod `
            -Uri "$BaseUrl/ask" `
            -Method POST `
            -ContentType "application/json" `
            -Body $body `
            -ErrorAction Stop

        Write-Host "`nRESPONSE:" -ForegroundColor Green

        $result | ConvertTo-Json -Depth 20

        if ($result.status -eq "success") {
            Write-Host "`nTEST PASSED" -ForegroundColor Green
            return $true
        }
        else {
            Write-Host "`nTEST FAILED: Workflow did not report success" -ForegroundColor Red
            return $false
        }
    }
    catch {
        Write-Host "`nTEST FAILED" -ForegroundColor Red
        Write-Host $_.Exception.Message -ForegroundColor Red

        if ($_.ErrorDetails.Message) {
            Write-Host $_.ErrorDetails.Message -ForegroundColor Red
        }

        return $false
    }
}

# ----------------------------------------
# TEST 1: Health Check
# ----------------------------------------

Write-Host "`nTEST 1: HEALTH CHECK" -ForegroundColor Yellow

try {
    $health = Invoke-RestMethod `
        -Uri "$BaseUrl/health" `
        -Method GET `
        -ErrorAction Stop

    $health | ConvertTo-Json -Depth 10
    Write-Host "HEALTH CHECK PASSED" -ForegroundColor Green
}
catch {
    Write-Host "HEALTH CHECK FAILED: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# ----------------------------------------
# TEST 2: Weather Only
# ----------------------------------------

$weatherResult = Test-AgentWorkflow `
    -TestName "WEATHER ONLY" `
    -Question "Get the current weather in Bengaluru."

# ----------------------------------------
# TEST 3: GitHub Only
# ----------------------------------------

$githubResult = Test-AgentWorkflow `
    -TestName "GITHUB ONLY" `
    -Question "Upload the existing weather_records.json file to GitHub."

# ----------------------------------------
# TEST 4: Weather + GitHub
# ----------------------------------------

$combinedResult = Test-AgentWorkflow `
    -TestName "WEATHER AND GITHUB" `
    -Question "Get the current weather in Paris and upload the weather record to GitHub."

# ----------------------------------------
# FINAL SUMMARY
# ----------------------------------------

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "TEST SUMMARY" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$tests = @(
    @{ Name = "Weather Only"; Result = $weatherResult },
    @{ Name = "GitHub Only"; Result = $githubResult },
    @{ Name = "Weather + GitHub"; Result = $combinedResult }
)

foreach ($test in $tests) {
    if ($test.Result) {
        Write-Host "$($test.Name): PASSED" -ForegroundColor Green
    }
    else {
        Write-Host "$($test.Name): FAILED" -ForegroundColor Red
    }
}

$passed = @($tests | Where-Object { $_.Result }).Count
$failed = $tests.Count - $passed

Write-Host "`nPassed: $passed / $($tests.Count)"
Write-Host "Failed: $failed / $($tests.Count)"

if ($failed -gt 0) {
    exit 1
}
