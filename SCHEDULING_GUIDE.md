# 자동 실행 설정 가이드

RSS 피드 수집기를 매일 자동으로 실행하는 방법을 안내합니다.

## 방법 1: Windows 작업 스케줄러 (권장) ⭐

**장점:**
- 현재 Python 코드를 그대로 사용
- 설정이 간단하고 빠름
- 추가 비용 없음
- 로컬에서 실행되어 안전

### 단계별 설정

#### 1단계: 배치 파일 생성

프로젝트 폴더에 `run_daily.bat` 파일을 생성합니다:

```batch
@echo off
cd /d c:\Netx_GAI_Work_Style\Security_RSS_collecting
python rss_collector.py -d 1 --email >> logs\daily_run.log 2>&1
echo Run completed at %date% %time% >> logs\daily_run.log
```

#### 2단계: 로그 폴더 생성

```powershell
cd c:\Netx_GAI_Work_Style\Security_RSS_collecting
mkdir logs
```

#### 3단계: Windows 작업 스케줄러 등록

**방법 A: GUI로 등록**

1. `Win + R` 키를 누르고 `taskschd.msc` 입력 후 Enter
2. 오른쪽 패널에서 **"기본 작업 만들기..."** 클릭
3. 작업 설정:
   - **이름**: "보안 뉴스 RSS 수집"
   - **설명**: "매일 아침 8시에 보안 뉴스를 수집하여 이메일로 전송"
   - **다음** 클릭

4. 트리거 설정:
   - **매일** 선택
   - **다음** 클릭
   - 시작 시간: **오전 8:00**
   - **다음** 클릭

5. 작업 설정:
   - **프로그램 시작** 선택
   - **다음** 클릭
   - 프로그램/스크립트: `c:\Netx_GAI_Work_Style\Security_RSS_collecting\run_daily.bat`
   - **다음** 클릭

6. **마침** 클릭

**방법 B: PowerShell로 등록 (빠른 방법)**

```powershell
# 작업 생성
$action = New-ScheduledTaskAction -Execute "c:\Netx_GAI_Work_Style\Security_RSS_collecting\run_daily.bat"
$trigger = New-ScheduledTaskTrigger -Daily -At 8:00AM
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERNAME" -LogonType S4U

Register-ScheduledTask -TaskName "보안뉴스RSS수집" -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description "매일 아침 8시에 보안 뉴스 수집"
```

#### 4단계: 테스트

```powershell
# 작업 스케줄러에서 수동 실행하여 테스트
schtasks /run /tn "보안뉴스RSS수집"

# 또는 배치 파일 직접 실행
c:\Netx_GAI_Work_Style\Security_RSS_collecting\run_daily.bat
```

#### 5단계: 확인

- 로그 파일 확인: `c:\Netx_GAI_Work_Style\Security_RSS_collecting\logs\daily_run.log`
- 이메일 수신 확인

---

## 방법 2: Google Apps Script

**장점:**
- 컴퓨터가 꺼져 있어도 실행
- 클라우드에서 실행

**단점:**
- Python 코드를 JavaScript로 완전히 다시 작성해야 함
- RSS 파싱 로직을 모두 재구현 필요
- Gmail API 설정 필요
- 복잡도가 높음

### 간단한 Google Apps Script 버전

> **참고**: 이 방법은 현재 Python 코드를 사용하지 않고, Google Apps Script로 새로 작성하는 것입니다.

1. https://script.google.com 접속
2. **새 프로젝트** 클릭
3. 다음 코드 입력:

```javascript
function fetchSecurityNewsAndEmail() {
  // RSS 피드 URL 목록
  const feeds = [
    'http://www.boannews.com/media/news_rss.xml?mkind=1',
    'https://nvd.nist.gov/feeds/xml/cve/misc/nvd-rss.xml',
    // ... 나머지 피드
  ];
  
  let emailBody = '<h1>보안 뉴스 RSS 수집 결과</h1>';
  let totalCount = 0;
  
  // 오늘 날짜
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  
  feeds.forEach(feedUrl => {
    try {
      const response = UrlFetchApp.fetch(feedUrl);
      const xml = XmlService.parse(response.getContentText());
      const root = xml.getRootElement();
      const channel = root.getChild('channel');
      const items = channel.getChildren('item');
      
      items.forEach(item => {
        const pubDate = new Date(item.getChildText('pubDate'));
        
        if (pubDate >= today) {
          const title = item.getChildText('title');
          const link = item.getChildText('link');
          const description = item.getChildText('description') || '';
          
          emailBody += `
            <div style="margin: 20px 0; padding: 15px; border-left: 3px solid #667eea;">
              <h3><a href="${link}">${title}</a></h3>
              <p>${description.substring(0, 200)}</p>
            </div>
          `;
          totalCount++;
        }
      });
    } catch (e) {
      Logger.log('Error fetching feed: ' + feedUrl);
    }
  });
  
  // 이메일 전송
  if (totalCount > 0) {
    GmailApp.sendEmail(
      'your_email@gmail.com',  // 수신 이메일
      `보안 뉴스 RSS 수집 결과 (${totalCount}건)`,
      '',
      {
        htmlBody: emailBody,
        name: '보안 뉴스 수집기'
      }
    );
  }
}

// 매일 실행 트리거 설정 (프로젝트 > 트리거 메뉴에서 설정)
```

4. 트리거 설정:
   - 왼쪽 메뉴에서 **트리거** (시계 아이콘) 클릭
   - 오른쪽 하단 **트리거 추가** 클릭
   - 설정:
     - 실행할 함수: `fetchSecurityNewsAndEmail`
     - 이벤트 소스: **시간 기반**
     - 시간 기반 트리거 유형: **일 타이머**
     - 시간 선택: **오전 8시~9시**
   - **저장** 클릭

---

## 방법 3: GitHub Actions (고급)

**장점:**
- 무료 (월 2000분)
- Python 코드 그대로 사용
- 버전 관리 가능

**단점:**
- GitHub에 코드 업로드 필요
- .env 파일을 GitHub Secrets로 설정해야 함

### 설정 방법

1. GitHub 저장소 생성
2. `.github/workflows/daily-run.yml` 파일 생성:

```yaml
name: Daily Security News Collection

on:
  schedule:
    - cron: '0 23 * * *'  # UTC 기준 (한국 시간 오전 8시)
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

3. GitHub 저장소 Settings > Secrets and variables > Actions에서 환경 변수 설정

---

## 권장 방법

### 🏆 **Windows 작업 스케줄러** (가장 추천)
- ✅ 가장 간단하고 빠름
- ✅ 현재 코드 그대로 사용
- ✅ 로컬에서 실행되어 안전
- ✅ 추가 비용 없음

### 조건부 추천
- 💻 **컴퓨터가 항상 켜져 있는 경우**: Windows 작업 스케줄러
- 🌐 **컴퓨터가 꺼져 있어도 실행 필요**: Google Apps Script 또는 GitHub Actions
- 📊 **버전 관리와 CI/CD가 필요한 경우**: GitHub Actions

## 문제 해결

### Windows 작업 스케줄러가 실행되지 않는 경우

1. 작업 스케줄러 라이브러리에서 작업 찾기
2. 오른쪽 클릭 > **속성**
3. **조건** 탭:
   - "컴퓨터의 AC 전원이 켜진 경우에만 작업 시작" 체크 해제
4. **설정** 탭:
   - "작업이 실행되지 않으면 다음 간격으로 다시 시작" 체크
5. **일반** 탭:
   - "사용자가 로그온했는지 여부에 관계없이 실행" 선택 (선택사항)

### 로그 확인

```powershell
# 로그 파일 확인
Get-Content c:\Netx_GAI_Work_Style\Security_RSS_collecting\logs\daily_run.log -Tail 50

# 또는 실시간 모니터링
Get-Content c:\Netx_GAI_Work_Style\Security_RSS_collecting\logs\daily_run.log -Wait
```

## 추가 팁

### 여러 시간대에 실행

```powershell
# 아침 8시
$trigger1 = New-ScheduledTaskTrigger -Daily -At 8:00AM
# 저녁 6시
$trigger2 = New-ScheduledTaskTrigger -Daily -At 6:00PM

Register-ScheduledTask -TaskName "보안뉴스RSS수집" -Action $action -Trigger $trigger1,$trigger2
```

### 평일만 실행

작업 스케줄러 GUI에서:
1. 트리거 > 고급 설정
2. "요일" 옵션에서 월~금 선택
