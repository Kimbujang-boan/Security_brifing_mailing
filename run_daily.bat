@echo off
REM 보안 뉴스 RSS 수집기 - 일일 실행 스크립트
REM 매일 아침 자동으로 최신 보안 뉴스를 수집하여 이메일로 전송합니다.

echo ============================================
echo 보안 뉴스 RSS 수집 시작
echo 시간: %date% %time%
echo ============================================

REM 프로젝트 디렉토리로 이동
cd /d c:\Netx_GAI_Work_Style\Security_RSS_collecting

REM Python 스크립트 실행 (최근 2일간 뉴스를 이메일로 전송)
python rss_collector.py -d 1 --email

REM 실행 결과 기록
echo.
echo ============================================
echo 수집 완료: %date% %time%
echo ============================================
echo.
