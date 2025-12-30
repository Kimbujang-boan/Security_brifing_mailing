#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
보안 뉴스 RSS 피드 수집기
오늘자 보안 및 취약점 뉴스를 여러 RSS 피드에서 수집합니다.
"""

import feedparser
import requests
from datetime import datetime, timedelta
from dateutil import parser as date_parser
import time
import argparse
import sys
import io
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import os

# Windows 콘솔 UTF-8 인코딩 설정
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


# RSS 피드 URL 설정
SECURITY_NEWS_RSS_URLS = [
    'http://www.boannews.com/media/news_rss.xml?mkind=1',  # 보안뉴스
]

VULNERABILITY_NEWS_RSS_URLS = [
    'https://nvd.nist.gov/feeds/xml/cve/misc/nvd-rss.xml',  # NVD — NIST (Recent CVEs RSS)
    'https://kevfeed.vercel.app/',  # CISA KEV (Known Exploited Vulnerabilities) - community RSS
    'https://www.boho.or.kr/kr/rss.do?bbsId=B0000302',  # KISA 보호나라 - 취약점 정보(RSS)
    'https://knvd.krcert.or.kr/rss/securityInfo.do',  # KR-CERT / KNVD - 취약점(RSS)
    'https://www.exploit-db.com/rss.xml',  # Exploit-DB - Exploits RSS
    'https://sec.cloudapps.cisco.com/security/center/psirtrss10/CiscoSecurityAdvisory.xml',  # Cisco Security Advisories (RSS)
    'https://www.vmware.com/security/advisories.xml',  # VMware Security Advisories (RSS)
    'https://api.msrc.microsoft.com/update-guide/rss',  # Microsoft Security Update Guide (RSS)
    'https://jvn.jp/en/rss/',  # JVN (Japan Vulnerability Notes) - RSS
    'http://rss.packetstormsecurity.org/news/'  # Packet Storm Security (RSS)
]


def is_within_days(published_date_str, days=0, debug=False):
    """
    주어진 날짜 문자열이 최근 N일 이내인지 확인
    
    Args:
        published_date_str: 날짜 문자열
        days: 확인할 일수 (0=오늘만, 1=오늘+어제, 7=최근 7일 등)
        debug: 디버그 모드
        
    Returns:
        bool: 최근 N일 이내이면 True, 아니면 False
    """
    if not published_date_str:
        return False
    
    try:
        # 날짜 파싱
        published_date = date_parser.parse(published_date_str)
        
        # 한국 시간으로 현재 날짜 구하기
        now = datetime.now()
        today = now.date()
        cutoff_date = today - timedelta(days=days)
        
        pub_date = published_date.date()
        
        if debug:
            print(f"      [DEBUG] 게시일: {pub_date}, 기준일: {cutoff_date} ~ {today}, 포함여부: {pub_date >= cutoff_date}")
        
        return pub_date >= cutoff_date
    except Exception as e:
        if debug:
            print(f"      [DEBUG] 날짜 파싱 오류: {e}")
        return False


def fetch_rss_feed(url, category_name, days=0, debug=False):
    """
    RSS 피드를 가져와서 최근 N일 이내 항목만 필터링
    
    Args:
        url: RSS 피드 URL
        category_name: 피드 카테고리 이름
        days: 확인할 일수
        debug: 디버그 모드
        
    Returns:
        list: 최근 N일 이내 항목 리스트
    """
    recent_entries = []
    
    try:
        print(f"\n피드 가져오는 중: {url}")
        
        # User-Agent 설정으로 일부 사이트의 차단 방지
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=15, verify=False)
        response.raise_for_status()
        
        # feedparser로 파싱
        feed = feedparser.parse(response.content)
        
        if feed.bozo and debug:
            print(f"  [DEBUG] 피드 파싱 경고: {url}")
            if hasattr(feed, 'bozo_exception'):
                print(f"   상세: {feed.bozo_exception}")
        
        # 피드 제목
        feed_title = feed.feed.get('title', 'Unknown Feed')
        
        if debug:
            print(f"  [DEBUG] 피드 제목: {feed_title}")
            print(f"  [DEBUG] 총 엔트리 수: {len(feed.entries)}")
        
        # 엔트리 처리
        for idx, entry in enumerate(feed.entries):
            # 게시 날짜 확인
            published = entry.get('published', entry.get('updated', ''))
            
            if debug and idx < 3:  # 처음 3개만 디버그 출력
                print(f"    [DEBUG] 엔트리 {idx+1}: {entry.get('title', 'No Title')[:50]}")
                print(f"      [DEBUG] 게시일 문자열: {published}")
            
            if is_within_days(published, days, debug and idx < 3):
                recent_entries.append({
                    'category': category_name,
                    'feed_title': feed_title,
                    'title': entry.get('title', 'No Title'),
                    'link': entry.get('link', ''),
                    'published': published,
                    'summary': entry.get('summary', entry.get('description', ''))
                })
        
        date_range = f"오늘자" if days == 0 else f"최근 {days+1}일간"
        print(f"✓ 완료: {feed_title} - {date_range} 항목 {len(recent_entries)}개")
        
    except requests.exceptions.Timeout:
        print(f"❌ 타임아웃: {url}")
    except requests.exceptions.SSLError as e:
        print(f"❌ SSL 인증서 오류: {url}")
        if debug:
            print(f"   상세: {e}")
    except requests.exceptions.RequestException as e:
        print(f"❌ 네트워크 오류: {url}")
        if debug:
            print(f"   상세: {e}")
    except Exception as e:
        print(f"❌ 오류 발생: {url}")
        if debug:
            print(f"   상세: {e}")
    
    return recent_entries


def generate_html_email(entries, days=0):
    """
    수집된 항목을 HTML 이메일 형식으로 변환
    
    Args:
        entries: 항목 리스트
        days: 확인한 일수
        
    Returns:
        str: HTML 형식의 이메일 본문
    """
    date_range = "오늘자" if days == 0 else f"최근 {days+1}일간"
    current_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{
                font-family: 'Malgun Gothic', '맑은 고딕', Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f5f5f5;
            }}
            .header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 30px;
                border-radius: 10px;
                margin-bottom: 20px;
                text-align: center;
            }}
            .header h1 {{
                margin: 0;
                font-size: 28px;
            }}
            .header p {{
                margin: 10px 0 0 0;
                opacity: 0.9;
            }}
            .summary {{
                background-color: #fff;
                padding: 20px;
                border-radius: 10px;
                margin-bottom: 20px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            .entry {{
                background-color: #fff;
                padding: 20px;
                margin-bottom: 15px;
                border-radius: 8px;
                border-left: 4px solid #667eea;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            .entry-header {{
                display: flex;
                align-items: center;
                margin-bottom: 10px;
            }}
            .category-badge {{
                display: inline-block;
                padding: 4px 12px;
                border-radius: 12px;
                font-size: 12px;
                font-weight: bold;
                margin-right: 10px;
            }}
            .security-news {{
                background-color: #ff6b6b;
                color: white;
            }}
            .vuln-news {{
                background-color: #4ecdc4;
                color: white;
            }}
            .feed-title {{
                color: #666;
                font-size: 14px;
            }}
            .entry-title {{
                font-size: 18px;
                font-weight: bold;
                color: #2c3e50;
                margin: 10px 0;
            }}
            .entry-title a {{
                color: #667eea;
                text-decoration: none;
            }}
            .entry-title a:hover {{
                text-decoration: underline;
            }}
            .entry-meta {{
                color: #7f8c8d;
                font-size: 13px;
                margin: 8px 0;
            }}
            .entry-summary {{
                color: #555;
                font-size: 14px;
                line-height: 1.6;
                margin-top: 10px;
                padding: 10px;
                background-color: #f8f9fa;
                border-radius: 4px;
            }}
            .footer {{
                text-align: center;
                margin-top: 30px;
                padding: 20px;
                color: #999;
                font-size: 12px;
            }}
            .no-news {{
                text-align: center;
                padding: 40px;
                background-color: #fff;
                border-radius: 10px;
                color: #999;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🔒 보안 뉴스 RSS 수집 결과</h1>
            <p>수집 일시: {current_date}</p>
            <p>수집 범위: {date_range}</p>
        </div>
    """
    
    if not entries:
        html += """
        <div class="no-news">
            <h2>📭 수집된 뉴스가 없습니다</h2>
            <p>지정한 기간 동안 새로운 보안 뉴스가 없습니다.</p>
        </div>
        """
    else:
        html += f"""
        <div class="summary">
            <h2>📊 요약</h2>
            <p>총 <strong>{len(entries)}개</strong>의 {date_range} 보안 뉴스를 찾았습니다.</p>
        </div>
        """
        
        for i, entry in enumerate(entries, 1):
            category_class = "security-news" if entry['category'] == "보안 뉴스" else "vuln-news"
            summary_text = entry.get('summary', '')
            if summary_text:
                # HTML 태그 제거 (간단한 방법)
                import re
                summary_text = re.sub('<[^<]+?>', '', summary_text)
                if len(summary_text) > 300:
                    summary_text = summary_text[:300] + '...'
            
            html += f"""
        <div class="entry">
            <div class="entry-header">
                <span class="category-badge {category_class}">{entry['category']}</span>
                <span class="feed-title">{entry['feed_title']}</span>
            </div>
            <div class="entry-title">
                <a href="{entry['link']}" target="_blank">{entry['title']}</a>
            </div>
            <div class="entry-meta">
                📅 {entry['published']}
            </div>
            """
            
            if summary_text:
                html += f"""
            <div class="entry-summary">
                {summary_text}
            </div>
                """
            
            html += """
        </div>
            """
    
    html += """
        <div class="footer">
            <p>이 이메일은 보안 뉴스 RSS 피드 수집기에 의해 자동으로 생성되었습니다.</p>
        </div>
    </body>
    </html>
    """
    
    return html


def send_email(entries, days=0):
    """
    수집된 뉴스를 이메일로 전송
    
    Args:
        entries: 항목 리스트
        days: 확인한 일수
        
    Returns:
        bool: 전송 성공 여부
    """
    # .env 파일에서 설정 로드
    load_dotenv()
    
    smtp_host = os.getenv('SMTP_HOST')
    smtp_port = int(os.getenv('SMTP_PORT', '587'))
    sender_email = os.getenv('SENDER_EMAIL')
    sender_password = os.getenv('SENDER_PASSWORD')
    receiver_email = os.getenv('RECEIVER_EMAIL')
    email_subject = os.getenv('EMAIL_SUBJECT', '보안 뉴스 RSS 수집 결과')
    
    # 필수 설정 확인
    if not all([smtp_host, sender_email, sender_password, receiver_email]):
        print("\n❌ 이메일 전송 실패: .env 파일에 필수 설정이 없습니다.")
        print("   .env.example 파일을 참고하여 .env 파일을 생성하세요.")
        return False
    
    try:
        print("\n📧 이메일 전송 중...")
        
        # 이메일 메시지 생성
        msg = MIMEMultipart('alternative')
        date_range = "오늘자" if days == 0 else f"최근 {days+1}일간"
        msg['Subject'] = f"{email_subject} ({date_range}, {len(entries)}건)"
        msg['From'] = sender_email
        msg['To'] = receiver_email
        
        # HTML 본문 생성
        html_body = generate_html_email(entries, days)
        html_part = MIMEText(html_body, 'html', 'utf-8')
        msg.attach(html_part)
        
        # SMTP 서버 연결 및 전송
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()  # TLS 암호화
            server.login(sender_email, sender_password)
            server.send_message(msg)
        
        print(f"✅ 이메일 전송 완료: {receiver_email}")
        return True
        
    except smtplib.SMTPAuthenticationError:
        print("\n❌ 이메일 인증 실패: 이메일 주소 또는 비밀번호를 확인하세요.")
        print("   Gmail의 경우 '앱 비밀번호'를 사용해야 합니다.")
        return False
    except Exception as e:
        print(f"\n❌ 이메일 전송 실패: {e}")
        return False


def print_entries(entries, days=0):
    """
    수집된 항목을 출력
    
    Args:
        entries: 항목 리스트
        days: 확인한 일수
    """
    date_range = "오늘자" if days == 0 else f"최근 {days+1}일간"
    
    if not entries:
        print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print(f"{date_range} 뉴스가 없습니다.")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        return
    
    print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"총 {len(entries)}개의 {date_range} 뉴스를 찾았습니다.")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
    
    for i, entry in enumerate(entries, 1):
        print(f"\n[{i}] [{entry['category']}] {entry['feed_title']}")
        print(f"제목: {entry['title']}")
        print(f"날짜: {entry['published']}")
        print(f"링크: {entry['link']}")
        
        if entry['summary']:
            # 요약이 너무 길면 일부만 표시
            summary = entry['summary'][:200].strip()
            if len(entry['summary']) > 200:
                summary += '...'
            print(f"요약: {summary}")
        
        print("-" * 80)


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description='보안 뉴스 RSS 피드 수집기')
    parser.add_argument('-d', '--days', type=int, default=0, 
                        help='최근 며칠간의 뉴스를 가져올지 지정 (기본값: 0=오늘만, 1=오늘+어제, 7=최근 7일)')
    parser.add_argument('--debug', action='store_true', 
                        help='디버그 모드 활성화')
    parser.add_argument('--email', action='store_true', 
                        help='수집 결과를 이메일로 전송')
    
    args = parser.parse_args()
    
    print("=" * 80)
    print("보안 뉴스 RSS 피드 수집기")
    print("=" * 80)
    print(f"현재 날짜: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    date_range = "오늘" if args.days == 0 else f"최근 {args.days+1}일"
    print(f"수집 범위: {date_range}")
    if args.debug:
        print("디버그 모드: 활성화")
    print("=" * 80)
    
    # SSL 경고 무시 (일부 사이트의 SSL 인증서 문제 회피)
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    all_entries = []
    
    # 보안 뉴스 피드 수집
    print("\n\n📰 보안 뉴스 피드 수집 중...")
    print("=" * 80)
    for url in SECURITY_NEWS_RSS_URLS:
        entries = fetch_rss_feed(url, "보안 뉴스", args.days, args.debug)
        all_entries.extend(entries)
        time.sleep(0.5)  # 서버 부하 방지를 위한 짧은 대기
    
    # 취약점 뉴스 피드 수집
    print("\n\n🔒 취약점 뉴스 피드 수집 중...")
    print("=" * 80)
    for url in VULNERABILITY_NEWS_RSS_URLS:
        entries = fetch_rss_feed(url, "취약점 뉴스", args.days, args.debug)
        all_entries.extend(entries)
        time.sleep(0.5)  # 서버 부하 방지를 위한 짧은 대기
    
    # 결과 출력
    print("\n\n" + "=" * 80)
    print("📊 수집 결과")
    print("=" * 80)
    print_entries(all_entries, args.days)
    
    # 이메일 전송 (옵션)
    if args.email:
        send_email(all_entries, args.days)
    
    print("\n\n✅ 수집 완료!")
    if not args.email:
        print(f"\n💡 팁: 이메일로 받으려면 --email 옵션을 사용하세요. 예: python rss_collector.py -d 7 --email")
    else:
        print(f"\n💡 팁: 더 많은 뉴스를 보려면 -d 옵션을 사용하세요. 예: python rss_collector.py -d 7 --email")


if __name__ == "__main__":
    main()
