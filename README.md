# 보안 뉴스 RSS 피드 수집기

보안 및 취약점 관련 뉴스를 여러 RSS 피드에서 자동으로 수집하는 Python 스크립트입니다.

## 기능

- 📰 **보안 뉴스 수집**: 보안뉴스 등의 보안 관련 RSS 피드에서 뉴스 수집
- 🔒 **취약점 정보 수집**: NVD, CISA KEV, KISA, KR-CERT, Exploit-DB 등 다양한 취약점 정보 소스 지원
- 📅 **날짜 필터링**: 오늘자 또는 최근 N일간의 뉴스만 필터링
- 📧 **이메일 알림**: 수집 결과를 HTML 형식의 이메일로 전송
- 🌏 **다국어 지원**: 한국 및 국제 보안 뉴스 소스 지원
- ⚠️ **오류 처리**: 네트워크 오류, SSL 인증서 문제 등을 적절히 처리
- 🐛 **디버그 모드**: 상세한 디버그 정보 출력 옵션

## 지원하는 RSS 피드

### 보안 뉴스
- 보안뉴스 (Boannews)

### 취약점 정보
- NVD (NIST National Vulnerability Database)
- CISA KEV (Known Exploited Vulnerabilities)
- KISA 보호나라 취약점 정보
- KR-CERT / KNVD 취약점
- Exploit-DB
- Cisco Security Advisories
- VMware Security Advisories
- Microsoft Security Update Guide
- JVN (Japan Vulnerability Notes)
- Packet Storm Security

## 설치

1. 필요한 패키지 설치:
```powershell
pip install -r requirements.txt
```

2. (선택) 이메일 기능 사용을 위한 설정:
```powershell
# .env.example을 .env로 복사
cp .env.example .env

# .env 파일을 편집하여 이메일 정보 입력
notepad .env
```

### Gmail 앱 비밀번호 생성 방법

Gmail을 사용하는 경우 다음 단계를 따라 앱 비밀번호를 생성하세요:

1. [Google 계정 관리](https://myaccount.google.com/)로 이동
2. **보안** 탭 선택
3. **2단계 인증** 활성화 (아직 활성화하지 않은 경우)
4. **보안** > **앱 비밀번호** 선택
5. 앱 선택: **메일**, 기기 선택: **Windows 컴퓨터** (또는 적절한 옵션)
6. **생성** 클릭
7. 생성된 16자리 비밀번호를 `.env` 파일의 `SENDER_PASSWORD`에 입력

## 사용법

### 기본 사용 (오늘자 뉴스만)
```powershell
python rss_collector.py
```

### 최근 N일간의 뉴스 수집
```powershell
# 최근 3일간의 뉴스 (오늘 + 이전 3일 = 총 4일)
python rss_collector.py -d 3

# 최근 7일간의 뉴스
python rss_collector.py -d 7
```

### 이메일로 결과 받기
```powershell
# 오늘자 뉴스를 이메일로
python rss_collector.py --email

# 최근 7일간의 뉴스를 이메일로
python rss_collector.py -d 7 --email
```

### 디버그 모드
```powershell
python rss_collector.py --debug
python rss_collector.py -d 7 --debug
```

### 모든 옵션 조합
```powershell
# 최근 3일간의 뉴스를 디버그 모드로 확인하고 이메일로도 받기
python rss_collector.py -d 3 --debug --email
```

## 출력 형식

스크립트는 다음과 같은 정보를 출력합니다:

- **카테고리**: 보안 뉴스 / 취약점 뉴스
- **피드 제목**: RSS 피드의 이름
- **기사 제목**: 뉴스 항목의 제목
- **게시 날짜**: 뉴스가 게시된 날짜와 시간
- **링크**: 원문 링크
- **요약**: 뉴스 요약 (있는 경우)

## 예제 출력

```
================================================================================
보안 뉴스 RSS 피드 수집기
================================================================================
현재 날짜: 2025-12-30 09:52:34
수집 범위: 최근 4일
================================================================================


📰 보안 뉴스 피드 수집 중...
================================================================================
피드 가져오는 중: http://www.boannews.com/media/news_rss.xml?mkind=1
✓ 완료: 보안뉴스 - 최근 4일간 항목 15개


🔒 취약점 뉴스 피드 수집 중...
================================================================================
피드 가져오는 중: https://nvd.nist.gov/feeds/xml/cve/misc/nvd-rss.xml
✓ 완료: NVD - Recent CVE Vulnerabilities - 최근 4일간 항목 45개
...
```

## 특징

- **안정성**: 개별 피드의 오류가 전체 수집 프로세스에 영향을 주지 않음
- **유연성**: 명령줄 옵션으로 수집 범위 조절 가능
- **한글 지원**: Windows 콘솔에서 한글이 깨지지 않도록 UTF-8 인코딩 처리
- **SSL 처리**: SSL 인증서 문제가 있는 사이트도 처리 가능

## 문제 해결

### SSL 인증서 오류
일부 사이트에서 SSL 인증서 오류가 발생할 수 있습니다. 스크립트는 자동으로 이를 처리하며, 해당 피드를 건너뛰고 계속 진행합니다.

### 타임아웃
네트워크가 느리거나 피드 서버의 응답이 없는 경우 타임아웃이 발생할 수 있습니다. 스크립트는 15초 타임아웃을 설정하고 있으며, 타임아웃 발생 시 해당 피드를 건너뜁니다.

### 한글 깨짐
Windows 콘솔에서 한글이 깨지는 경우, 스크립트는 자동으로 UTF-8 인코딩을 설정합니다.

## 라이선스

이 프로젝트는 자유롭게 사용 및 수정할 수 있습니다.
