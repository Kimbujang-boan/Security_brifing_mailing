# 이메일 알림 기능 빠른 시작 가이드

이 가이드는 RSS 피드 수집 결과를 이메일로 받는 방법을 설명합니다.

## 📋 사전 준비

### 1단계: 의존성 설치

```powershell
cd c:\Netx_GAI_Work_Style\Security_RSS_collecting
pip install -r requirements.txt
```

### 2단계: .env 파일 생성

```powershell
# .env.example을 .env로 복사
copy .env.example .env

# .env 파일 편집
notepad .env
```

### 3단계: Gmail 앱 비밀번호 생성 (Gmail 사용 시)

> **중요**: Gmail은 일반 비밀번호가 아닌 "앱 비밀번호"를 사용해야 합니다.

1. https://myaccount.google.com/ 접속
2. 왼쪽 메뉴에서 **보안** 클릭
3. **Google에 로그인** 섹션에서 **2단계 인증** 활성화
   - 이미 활성화되어 있다면 다음 단계로
4. 2단계 인증 페이지 하단의 **앱 비밀번호** 클릭
5. 앱 선택: **메일**
6. 기기 선택: **Windows 컴퓨터** (또는 기타)
7. **생성** 버튼 클릭
8. 생성된 16자리 비밀번호 복사 (공백 제외)

### 4단계: .env 파일 설정

`.env` 파일을 다음과 같이 편집하세요:

```properties
# SMTP 서버 설정 (Gmail)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587

# 발신 이메일 (본인의 Gmail 주소)
SENDER_EMAIL=your_email@gmail.com
SENDER_PASSWORD=abcd efgh ijkl mnop  # 3단계에서 생성한 앱 비밀번호

# 수신 이메일 (결과를 받을 이메일 주소)
RECEIVER_EMAIL=recipient@example.com

# 이메일 제목 (선택사항)
EMAIL_SUBJECT=보안 뉴스 RSS 수집 결과
```

**주의사항**:
- `SENDER_EMAIL`: 본인의 Gmail 주소
- `SENDER_PASSWORD`: 일반 비밀번호 **아님**, 앱 비밀번호 사용!
- `RECEIVER_EMAIL`: 결과를 받을 이메일 (본인 또는 다른 사람)

## 🚀 사용 방법

### 기본 사용

```powershell
# 오늘자 뉴스를 이메일로
python rss_collector.py --email
```

### 날짜 범위 지정

```powershell
# 최근 7일간의 뉴스를 이메일로
python rss_collector.py -d 7 --email

# 최근 3일간의 뉴스를 이메일로
python rss_collector.py -d 3 --email
```

### 디버그 모드와 함께

```powershell
# 디버그 정보를 보면서 이메일도 전송
python rss_collector.py -d 7 --debug --email
```

## 📧 이메일 형식

이메일은 다음과 같은 형식으로 전송됩니다:

- **제목**: `보안 뉴스 RSS 수집 결과 (최근 7일간, 45건)`
- **본문**: HTML 형식
  - 그라데이션 헤더
  - 수집 일시 및 범위 표시
  - 카테고리별 색상 배지 (보안 뉴스: 빨강, 취약점: 청록)
  - 각 뉴스 항목마다:
    - 제목 (클릭 시 원문 링크로 이동)
    - 게시 날짜
    - 요약 (있는 경우)

## ❌ 문제 해결

### "이메일 전송 실패: .env 파일에 필수 설정이 없습니다"

- `.env` 파일이 존재하는지 확인
- 파일 이름이 정확히 `.env`인지 확인 (`.env.example` 아님)
- 필수 항목이 모두 채워져 있는지 확인

### "이메일 인증 실패: 이메일 주소 또는 비밀번호를 확인하세요"

- Gmail 앱 비밀번호를 올바르게 생성했는지 확인
- `.env`의 `SENDER_PASSWORD`에 일반 비밀번호가 아닌 **앱 비밀번호**를 입력했는지 확인
- 2단계 인증이 활성화되어 있는지 확인

### "SMTP 연결 오류"

- 인터넷 연결 확인
- 방화벽이 포트 587을 차단하지 않는지 확인
- SMTP_HOST와 SMTP_PORT가 올바른지 확인

## 🔒 보안 주의사항

1. **.env 파일을 절대 Git에 커밋하지 마세요!**
   - `.gitignore`에 이미 추가되어 있습니다
   
2. **앱 비밀번호는 안전하게 보관하세요**
   - 다른 사람과 공유하지 마세요
   - 공개 저장소에 업로드하지 마세요

3. **필요 없는 앱 비밀번호는 삭제하세요**
   - Google 계정 관리 > 보안 > 앱 비밀번호에서 삭제 가능

## 📝 기타 이메일 제공업체

### Outlook/Hotmail

```properties
SMTP_HOST=smtp-mail.outlook.com
SMTP_PORT=587
SENDER_EMAIL=your_email@outlook.com
SENDER_PASSWORD=your_password
```

### Naver

```properties
SMTP_HOST=smtp.naver.com
SMTP_PORT=587
SENDER_EMAIL=your_id@naver.com
SENDER_PASSWORD=your_password
```

**참고**: Naver는 SMTP 인증을 위해 [메일 환경설정](https://mail.naver.com/)에서 "POP3/SMTP 사용"을 활성화해야 합니다.

## ✅ 성공 메시지

이메일 전송이 성공하면 다음과 같은 메시지가 표시됩니다:

```
📧 이메일 전송 중...
✅ 이메일 전송 완료: recipient@example.com
```

이메일을 확인하여 HTML 형식으로 잘 전송되었는지 확인하세요!
