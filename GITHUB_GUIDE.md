# GitHub 연결 가이드

프로젝트를 GitHub에 업로드하고 버전 관리를 시작하는 방법입니다.

## 사전 준비

### 1. Git 설치 확인

```powershell
git --version
```

Git이 설치되어 있지 않다면 https://git-scm.com/download/win 에서 다운로드하세요.

### 2. Git 사용자 정보 설정 (최초 1회)

```powershell
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

## GitHub 저장소 생성 및 연결

### 방법 1: 명령줄로 연결 (추천)

#### 1단계: GitHub에서 새 저장소 생성

1. https://github.com 로그인
2. 오른쪽 상단 `+` 버튼 클릭 → **New repository**
3. 저장소 정보 입력:
   - **Repository name**: `security-rss-collector` (원하는 이름)
   - **Description**: "보안 및 취약점 뉴스 RSS 피드 자동 수집기"
   - **Public** 또는 **Private** 선택
   - ⚠️ **"Initialize this repository with a README" 체크 해제** (이미 로컬에 파일이 있으므로)
4. **Create repository** 클릭

#### 2단계: 로컬 Git 저장소 초기화

```powershell
# 프로젝트 디렉토리로 이동
cd c:\Netx_GAI_Work_Style\Security_RSS_collecting

# Git 저장소 초기화
git init

# 현재 상태 확인
git status
```

#### 3단계: .env 파일이 제외되었는지 확인

```powershell
# .gitignore 내용 확인
cat .gitignore
```

출력에 `.env`가 포함되어 있는지 확인하세요. (이미 추가되어 있습니다!)

#### 4단계: 파일 추가 및 커밋

```powershell
# 모든 파일 스테이징 (.gitignore에 있는 파일은 자동 제외됨)
git add .

# 커밋
git commit -m "Initial commit: Security RSS news collector with email feature"

# 브랜치 이름 확인 및 변경 (필요시)
git branch -M main
```

#### 5단계: GitHub 원격 저장소 연결

```powershell
# GitHub 저장소 URL로 변경하세요
git remote add origin https://github.com/YOUR_USERNAME/security-rss-collector.git

# 원격 저장소 확인
git remote -v
```

#### 6단계: GitHub에 푸시

```powershell
# 첫 푸시
git push -u origin main
```

**인증 요청이 나오면:**
- Username: GitHub 사용자명
- Password: **Personal Access Token** (일반 비밀번호 아님!)

#### Personal Access Token 생성 방법:

1. GitHub > Settings > Developer settings > Personal access tokens > Tokens (classic)
2. **Generate new token (classic)** 클릭
3. 설정:
   - Note: "RSS Collector Repo Access"
   - Expiration: 90 days (또는 원하는 기간)
   - ✅ **repo** (전체 체크)
4. **Generate token** 클릭
5. 생성된 토큰 복사 (다시 볼 수 없으므로 안전한 곳에 저장!)

---

### 방법 2: GitHub Desktop 사용 (GUI)

#### 1단계: GitHub Desktop 설치

https://desktop.github.com/ 에서 다운로드 및 설치

#### 2단계: 저장소 추가

1. GitHub Desktop 실행
2. **File** > **Add Local Repository**
3. 폴더 선택: `c:\Netx_GAI_Work_Style\Security_RSS_collecting`
4. "This directory does not appear to be a Git repository" 나오면:
   - **Create a Repository** 클릭
5. **Publish repository** 클릭
6. 저장소 이름 확인 및 Public/Private 선택
7. **Publish repository** 클릭

---

## 이후 작업 흐름

### 파일 변경 후 GitHub에 업로드

```powershell
# 변경 사항 확인
git status

# 변경된 파일 추가
git add .

# 커밋
git commit -m "Add new feature: email notifications"

# GitHub에 푸시
git push
```

### 최신 코드 가져오기 (다른 컴퓨터에서)

```powershell
# 저장소 클론
git clone https://github.com/YOUR_USERNAME/security-rss-collector.git
cd security-rss-collector

# .env 파일 생성 (이 파일은 Git에 없으므로 수동으로 생성)
cp .env.example .env
notepad .env

# 의존성 설치
pip install -r requirements.txt

# 실행
python rss_collector.py --email
```

---

## 보안 주의사항

### ✅ 이미 설정된 보안 조치

`.gitignore` 파일에 다음이 포함되어 있어 안전합니다:
```
.env
*.pyc
__pycache__/
output.txt
```

### ⚠️ 확인해야 할 사항

#### 실수로 .env를 커밋한 경우 (긴급)

```powershell
# Git 히스토리에서 완전히 제거
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch .env" \
  --prune-empty --tag-name-filter cat -- --all

# 강제 푸시
git push origin --force --all

# GitHub에서 비밀번호 즉시 변경!
```

더 나은 방법: https://github.com/settings/tokens 에서 노출된 토큰 삭제 후 재생성

---

## GitHub Actions 자동 실행 설정 (선택사항)

프로젝트를 GitHub에 올리면 GitHub Actions를 사용하여 무료로 자동 실행할 수 있습니다.

### 1단계: Secrets 설정

1. GitHub 저장소 페이지
2. **Settings** > **Secrets and variables** > **Actions**
3. **New repository secret** 클릭
4. 다음 Secrets 추가:
   - `SMTP_HOST`: smtp.gmail.com
   - `SMTP_PORT`: 587
   - `SENDER_EMAIL`: your_email@gmail.com
   - `SENDER_PASSWORD`: your_app_password
   - `RECEIVER_EMAIL`: recipient@example.com

### 2단계: Workflow 파일 생성

```powershell
# .github/workflows 폴더 생성
mkdir .github
mkdir .github\workflows

# workflow 파일 생성
notepad .github\workflows\daily-collection.yml
```

다음 내용 입력:

```yaml
name: Daily Security News Collection

on:
  schedule:
    - cron: '0 23 * * *'  # UTC 23:00 = 한국 시간 오전 8:00
  workflow_dispatch:  # 수동 실행 가능

jobs:
  collect-news:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
    
    - name: Create .env file
      run: |
        echo "SMTP_HOST=${{ secrets.SMTP_HOST }}" >> .env
        echo "SMTP_PORT=${{ secrets.SMTP_PORT }}" >> .env
        echo "SENDER_EMAIL=${{ secrets.SENDER_EMAIL }}" >> .env
        echo "SENDER_PASSWORD=${{ secrets.SENDER_PASSWORD }}" >> .env
        echo "RECEIVER_EMAIL=${{ secrets.RECEIVER_EMAIL }}" >> .env
    
    - name: Run collector
      run: python rss_collector.py -d 1 --email
```

### 3단계: GitHub에 푸시

```powershell
git add .github
git commit -m "Add GitHub Actions workflow for daily collection"
git push
```

### 4단계: 확인

1. GitHub 저장소 > **Actions** 탭
2. 워크플로우 확인
3. **Run workflow** 버튼으로 수동 테스트 가능

---

## 문제 해결

### "fatal: not a git repository"

```powershell
git init
```

### "authentication failed"

Personal Access Token을 사용했는지 확인. 일반 비밀번호는 2021년부터 사용 불가.

### "remote origin already exists"

```powershell
git remote remove origin
git remote add origin https://github.com/YOUR_USERNAME/security-rss-collector.git
```

### 변경사항이 너무 많아서 확인하기 어려운 경우

```powershell
# 특정 파일만 확인
git diff rss_collector.py

# 변경된 파일 목록만
git diff --name-only
```

---

## 유용한 Git 명령어

```powershell
# 현재 상태 확인
git status

# 커밋 히스토리 보기
git log --oneline

# 브랜치 목록
git branch

# 새 브랜치 생성 및 전환
git checkout -b feature/new-feature

# 원격 저장소 최신 정보 가져오기
git fetch

# 로컬과 원격 차이 확인
git diff origin/main

# 마지막 커밋 취소 (파일은 유지)
git reset --soft HEAD~1
```

---

## README.md 작성 권장사항

GitHub 저장소에 다음 내용을 포함하는 것이 좋습니다:

```markdown
# Security RSS News Collector

보안 및 취약점 관련 뉴스를 자동으로 수집하여 이메일로 전송하는 Python 스크립트

## 주요 기능
- 11개의 주요 보안 RSS 피드 자동 수집
- HTML 형식 이메일 알림
- 날짜별 필터링
- Windows 작업 스케줄러 지원

## 설치 방법
[README.md 내용 참고]

## 사용 방법
[README.md 내용 참고]

## 라이선스
MIT
```

---

현재 프로젝트는 `.gitignore`가 이미 설정되어 있어 안전하게 GitHub에 업로드할 수 있습니다! 🎉
