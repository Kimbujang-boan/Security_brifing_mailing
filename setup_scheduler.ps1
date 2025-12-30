# Windows 작업 스케줄러 등록 스크립트
# 관리자 권한으로 PowerShell을 실행한 후 이 스크립트를 실행하세요

# 작업 설정
$taskName = "보안뉴스RSS수집"
$description = "매일 아침 8시에 보안 뉴스를 수집하여 이메일로 전송합니다"
$scriptPath = "c:\Netx_GAI_Work_Style\Security_RSS_collecting\run_daily.bat"
$logPath = "c:\Netx_GAI_Work_Style\Security_RSS_collecting\logs"

# 로그 폴더 생성
if (-not (Test-Path $logPath)) {
    New-Item -ItemType Directory -Path $logPath
    Write-Host "로그 폴더 생성됨: $logPath"
}

# 기존 작업이 있으면 삭제
$existingTask = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existingTask) {
    Write-Host "기존 작업을 삭제합니다..."
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
}

# 작업 생성
Write-Host "작업 스케줄러에 등록 중..."

$action = New-ScheduledTaskAction -Execute $scriptPath -WorkingDirectory "c:\Netx_GAI_Work_Style\Security_RSS_collecting"
$trigger = New-ScheduledTaskTrigger -Daily -At 8:00AM

# 설정: 배터리 모드에서도 실행, AC 전원 필요 없음
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -RunOnlyIfNetworkAvailable `
    -MultipleInstances IgnoreNew

# 현재 사용자로 실행
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType S4U -RunLevel Limited

# 작업 등록
Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Description $description `
    -Force

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "작업 스케줄러 등록 완료!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "작업 이름: $taskName"
Write-Host "실행 시간: 매일 오전 8:00"
Write-Host "스크립트: $scriptPath"
Write-Host ""
Write-Host "테스트 실행:" -ForegroundColor Yellow
Write-Host "  schtasks /run /tn `"$taskName`"" -ForegroundColor Cyan
Write-Host ""
Write-Host "상태 확인:" -ForegroundColor Yellow
Write-Host "  Get-ScheduledTask -TaskName `"$taskName`"" -ForegroundColor Cyan
Write-Host ""
Write-Host "작업 삭제:" -ForegroundColor Yellow
Write-Host "  Unregister-ScheduledTask -TaskName `"$taskName`" -Confirm:`$false" -ForegroundColor Cyan
Write-Host ""

# 테스트 실행 여부 확인
$runTest = Read-Host "지금 테스트 실행하시겠습니까? (Y/N)"
if ($runTest -eq 'Y' -or $runTest -eq 'y') {
    Write-Host ""
    Write-Host "테스트 실행 중..." -ForegroundColor Yellow
    Start-ScheduledTask -TaskName $taskName
    Write-Host "작업이 시작되었습니다. 이메일을 확인하세요!" -ForegroundColor Green
}
