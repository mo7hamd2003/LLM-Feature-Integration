Get-ChildItem tests\test_payloads\*.json | ForEach-Object {
    Write-Host "=== $($_.Name) ==="
    $body = Get-Content $_.FullName -Raw
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8000/pr-risk" `
            -Method Post `
            -ContentType "application/json" `
            -Body $body
        $response | ConvertTo-Json -Depth 10
    } catch {
        Write-Host "REQUEST FAILED: $($_.Exception.Message)"
    }
    Write-Host ""
}