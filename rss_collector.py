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
import json
import pytz
import re

# Windows 콘솔 UTF-8 인코딩 설정
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


# RSS 피드 URL 설정
SECURITY_NEWS_RSS_URLS = [
    'http://www.boannews.com/media/news_rss.xml?mkind=1',  # 보안뉴스
]

VULNERABILITY_NEWS_RSS_URLS = [
    # === 작동하는 RSS 피드 (검증됨) ===
    'https://www.exploit-db.com/rss.xml',  # Exploit-DB - Exploits ✅
    'https://api.msrc.microsoft.com/update-guide/rss',  # Microsoft Security Update Guide ✅
    'https://www.boho.or.kr/kr/rss.do?bbsId=B0000302',  # KISA 보호나라 (가끔 업데이트)
    'https://knvd.krcert.or.kr/rss/securityInfo.do',  # KR-CERT / KNVD (가끔 업데이트)
    'https://sec.cloudapps.cisco.com/security/center/psirtrss10/CiscoSecurityAdvisory.xml',  # Cisco
    
    # === 새로 추가된 피드 ===
    'https://www.cisa.gov/cybersecurity-advisories/all.xml',  # CISA 공식 (KEV 대체)
    'https://www.us-cert.gov/ncas/current-activity.xml',  # US-CERT Current Activity
    'https://github.com/advisories.atom',  # GitHub Security Advisories
    
    # 참고: NVD는 API로 별도 수집 (RSS는 구식 데이터)
]

# CVSS 최소 점수 (이 점수 이상만 표시)
MIN_CVSS_SCORE = 4.0

# 한국 시간대
KST = pytz.timezone('Asia/Seoul')

# CISA KEV 캐시 (빠른 조회를 위해)
CISA_KEV_CACHE = set()


def load_cisa_kev():
    """CISA KEV (Known Exploited Vulnerabilities) 목록 로드"""
    global CISA_KEV_CACHE
    
    try:
        url = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        vulnerabilities = data.get('vulnerabilities', [])
        
        for vuln in vulnerabilities:
            cve_id = vuln.get('cveID', '')
            if cve_id:
                CISA_KEV_CACHE.add(cve_id)
        
        print(f"✅ CISA KEV 로드 완료: {len(CISA_KEV_CACHE)}개")
    except Exception as e:
        print(f"⚠️ CISA KEV 로드 실패 (계속 진행): {e}")


def is_in_cisa_kev(cve_id):
    """CVE가 CISA KEV에 있는지 확인"""
    return cve_id in CISA_KEV_CACHE


def parse_cpe_uri(cpe_uri):
    """
    CPE URI에서 vendor와 product 추출
    형식: cpe:2.3:a:vendor:product:version:...
    """
    try:
        parts = cpe_uri.split(':')
        if len(parts) >= 5:
            vendor = parts[3].replace('_', ' ').title()
            product = parts[4].replace('_', ' ').title()
            
            # 더 읽기 좋게 포맷팅
            if vendor.lower() in product.lower():
                # 중복 제거 (예: "Microsoft Microsoft Exchange" -> "Microsoft Exchange")
                return product
            else:
                return f"{vendor} {product}"
    except:
        pass
    
    return "Unknown Product"


def extract_product_from_text(text, cve_id=""):
    """
    CVE 설명 또는 제목에서 제품명 추출 (개선된 버전)
    """
    if not text:
        return "Unknown Product"
    
    # 제외할 단어 목록 (제품명이 아님)
    exclude_words = {
        'this', 'that', 'these', 'those', 'missing', 'null', 'unknown',
        'vulnerability', 'security', 'cve', 'exploit', 'information', 
        'remote', 'code', 'execution', 'denial', 'service', 'buffer', 
        'overflow', 'pointer', 'dereference', 'heap', 'leak', 'memory'
    }
    
    # 패턴 1: "in [Product]" 형식
    patterns = [
        r'(?:in|affecting|for)\s+([A-Z][A-Za-z0-9]+(?:\s+[A-Z][A-Za-z0-9]+){0,2})(?:\s+(?:before|through|prior|version|v\d|\d|allows|could|has))',
        r'([A-Z][A-Za-z0-9]+(?:\s+[A-Z][A-Za-z0-9]+){0,2})\s+(?:has a vulnerability|allows)',
        r'(?:vulnerability in|issue in|flaw in)\s+([A-Z][A-Za-z0-9]+(?:\s+[A-Z][A-Za-z0-9]+){0,2})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            product = match.group(1).strip()
            # CVE 패턴 제외 (CVE-2024-1234 형식)
            if re.match(r'CVE-\d{4}-\d+', product, re.IGNORECASE):
                continue
            # 제외 단어 체크
            product_lower = product.lower()
            if product_lower in exclude_words:
                continue
            # 제외 단어가 포함되어 있는지 체크
            if any(word in product_lower for word in ['this', 'missing', 'null']):
                continue
            if 3 < len(product) < 50:
                return product
    
    # 패턴 2: 첫 번째 대문자로 시작하는 단어들 (제목에서)
    if len(text) < 150:  # 제목일 가능성
        words = text.split()
        capitalized = []
        for word in words[:8]:  # 처음 8단어만
            clean_word = word.strip('.,;:()[]')
            if not clean_word:
                continue
            # CVE 패턴 제외
            if re.match(r'CVE-\d{4}', clean_word, re.IGNORECASE):
                continue
            # 대문자로 시작하고 제외 단어가 아닌 경우
            if clean_word[0].isupper():
                word_lower = clean_word.lower()
                if word_lower not in exclude_words and word_lower not in ['in', 'a', 'the', 'for', 'and', 'or', 'of', 'to', 'is', 'are']:
                    capitalized.append(clean_word)
                    if len(capitalized) >= 2:  # 2개만 있어도 충분
                        break
        
        if capitalized:
            product = ' '.join(capitalized)
            if 3 < len(product) < 50:
                return product
    
    return "Unknown Product"


def extract_products_from_cve(cve_data, description="", title=""):
    """
    NVD CVE 데이터에서 제품명 추출
    1. CPE 사용 (있는 경우)
    2. 설명 텍스트 파싱 (CPE 없는 경우)
    3. 제목 파싱 (fallback)
    """
    products = set()
    
    try:
        # 1. CPE에서 추출 시도
        configurations = cve_data.get('configurations', [])
        
        for config in configurations:
            nodes = config.get('nodes', [])
            for node in nodes:
                cpe_matches = node.get('cpeMatch', [])
                for cpe_match in cpe_matches:
                    if cpe_match.get('vulnerable', True):
                        cpe_uri = cpe_match.get('criteria', '')
                        if cpe_uri:
                            product = parse_cpe_uri(cpe_uri)
                            if product != "Unknown Product":
                                products.add(product)
        
        # CPE에서 제품을 찾았으면 반환
        if products:
            return list(products)
        
        # 2. 설명에서 추출 (CPE 없을 때)
        if description:
            product = extract_product_from_text(description)
            if product != "Unknown Product":
                products.add(product)
        
        # 3. 제목에서 추출 (fallback)
        if not products and title:
            product = extract_product_from_text(title)
            if product != "Unknown Product":
                products.add(product)
    
    except Exception as e:
        pass
    
    if not products:
        return ["Unknown Product"]
    
    return list(products)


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


def fetch_nvd_api(days=0, debug=False):
    """
    NVD API를 사용하여 최신 CVE 정보를 가져옴
    
    Args:
        days: 확인할 일수
        debug: 디버그 모드
        
    Returns:
        list: CVE 항목 리스트
    """
    nvd_entries = []
    
    try:
        print(f"\n📡 NVD API에서 CVE 정보 가져오는 중...")
        
        # 날짜 범위 설정
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # NVD API 2.0 endpoint
        url = "https://services.nvd.nist.gov/rest/json/cves/2.0"
        params = {
            'pubStartDate': start_date.strftime('%Y-%m-%dT00:00:00.000'),
            'pubEndDate': end_date.strftime('%Y-%m-%dT23:59:59.999'),
            'resultsPerPage': 100  # 최대 100개
        }
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        if debug:
            print(f"  [DEBUG] API URL: {url}")
            print(f"  [DEBUG] 시작일: {start_date.strftime('%Y-%m-%d')}")
            print(f"  [DEBUG] 종료일: {end_date.strftime('%Y-%m-%d')}")
        
        response = requests.get(url, params=params, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        if debug:
            print(f"  [DEBUG] 전체 CVE 수: {data.get('totalResults', 0)}")
        
        # CVE 데이터 파싱
        vulnerabilities = data.get('vulnerabilities', [])
        
        for vuln in vulnerabilities:
            cve = vuln.get('cve', {})
            cve_id = cve.get('id', 'Unknown CVE')
            
            # 설명 추출
            descriptions = cve.get('descriptions', [])
            description = ''
            for desc in descriptions:
                if desc.get('lang') == 'en':
                    description = desc.get('value', '')
                    break
            
            # 게시일
            published = cve.get('published', '')
            
            # CVSS 점수 추출 (있는 경우)
            metrics = cve.get('metrics', {})
            cvss_score = None
            if 'cvssMetricV31' in metrics and metrics['cvssMetricV31']:
                cvss_score = metrics['cvssMetricV31'][0].get('cvssData', {}).get('baseScore', None)
            elif 'cvssMetricV2' in metrics and metrics['cvssMetricV2']:
                cvss_score = metrics['cvssMetricV2'][0].get('cvssData', {}).get('baseScore', None)
            
            # CVSS 4.0 미만은 스킵
            if cvss_score is None or cvss_score < MIN_CVSS_SCORE:
                if debug:
                    print(f"  [DEBUG] {cve_id} - CVSS {cvss_score}, 스킵 (최소 {MIN_CVSS_SCORE} 필요)")
                continue
            
            # CISA KEV 확인
            in_kev = is_in_cisa_kev(cve_id)
            kev_marker = " ⚠️ (실제 악용)" if in_kev else ""
            
            # 제품명 추출 (CPE 우선, 없으면 텍스트 파싱)
            products = extract_products_from_cve(cve, description=description, title=cve_id)
            product = products[0] if products else "Unknown Product"
            
            nvd_entries.append({
                'category': '취약점 뉴스',
                'feed_title': 'NVD (National Vulnerability Database)',
                'title': f"{cve_id} (CVSS: {cvss_score}){kev_marker}",
                'link': f"https://nvd.nist.gov/vuln/detail/{cve_id}",
                'published': published,
                'summary': description[:300] if description else 'No description available.',
                'cvss_score': cvss_score,
                'in_kev': in_kev,
                'product': product,
                'products': products,  # 모든 영향받는 제품 리스트
                'cve_id': cve_id
            })

        
        filtered_count = len(nvd_entries)
        total_count = len(vulnerabilities)
        print(f"✅ 완료: NVD API - {filtered_count}개의 CVE 수집 (전체 {total_count}개 중 CVSS {MIN_CVSS_SCORE}+ 필터링)")

        
    except requests.exceptions.Timeout:
        print(f"❌ NVD API 타임아웃")
    except requests.exceptions.RequestException as e:
        print(f"❌ NVD API 네트워크 오류")
        if debug:
            print(f"   상세: {e}")
    except Exception as e:
        print(f"❌ NVD API 오류 발생")
        if debug:
            print(f"   상세: {e}")
    
    return nvd_entries


def generate_product_table(entries):
    """CVE 항목에서 취약한 제품 테이블 생성"""
    products = {}
    
    for entry in entries:
        # CVSS 4.0+ 또는 실제 악용(KEV) 항목 포함
        cvss = entry.get('cvss_score')
        in_kev = entry.get('in_kev', False)
        
        if (cvss and cvss >= MIN_CVSS_SCORE) or in_kev:
            product = entry.get('product', 'Unknown')
            
            # CVE ID 추출 (안전하게)
            cve_id = entry.get('cve_id')
            if not cve_id:
                title = entry.get('title', '')
                if title:
                    parts = title.split()
                    cve_id = parts[0] if parts else 'N/A'
                else:
                    cve_id = 'N/A'
            
            if product not in products:
                products[product] = []
            
            products[product].append({
                'cve': cve_id,
                'cvss': cvss if cvss else 0,  # KEV는 CVSS 없으므로 0
                'kev': in_kev
            })
    
    if not products:
        return ""
    
    table_html = """
    <div class="product-table">
        <h2 style="color: #667eea; margin-bottom: 15px;">📊 취약한 제품 요약 (CVSS 4.0+)</h2>
        <table style="width: 100%; border-collapse: collapse; background-color: white;">
            <thead>
                <tr style="background-color: #667eea; color: white;">
                    <th style="padding: 12px; text-align: left; border: 1px solid #ddd;">제품명</th>
                    <th style="padding: 12px; text-align: center; border: 1px solid #ddd;">CVE 수</th>
                    <th style="padding: 12px; text-align: center; border: 1px solid #ddd;">최고 CVSS</th>
                    <th style="padding: 12px; text-align: center; border: 1px solid #ddd;">실제 악용</th>
                </tr>
            </thead>
            <tbody>
    """
    
    # 제품별로 정렬 (CVE 수 기준)
    sorted_products = sorted(products.items(), key=lambda x: len(x[1]), reverse=True)
    
    for product, cves in sorted_products[:20]:  # 상위 20개만
        cve_count = len(cves)
        
        # None이 아닌 CVSS 점수만 필터링
        valid_cvss = [c['cvss'] for c in cves if c.get('cvss') is not None and isinstance(c.get('cvss'), (int, float))]
        max_cvss = max(valid_cvss) if valid_cvss else 0
        kev_count = sum([1 for c in cves if c['kev']])
        kev_text = f"⚠️ {kev_count}건" if kev_count > 0 else "-"
        
        cvss_color = "#d9534f" if max_cvss >= 9.0 else "#f0ad4e" if max_cvss >= 7.0 else "#5bc0de"
        cvss_display = f"{max_cvss:.1f}" if max_cvss > 0 else "N/A"
        
        table_html += f"""
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd;">{product}</td>
                    <td style="padding: 10px; text-align: center; border: 1px solid #ddd;">{cve_count}</td>
                    <td style="padding: 10px; text-align: center; border: 1px solid #ddd; color: {cvss_color}; font-weight: bold;">{cvss_display}</td>
                    <td style="padding: 10px; text-align: center; border: 1px solid #ddd;">{kev_text}</td>
                </tr>
        """
    
    table_html += """
            </tbody>
        </table>
    </div>
    <br><br>
    """
    
    return table_html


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
    
    # KST 시간으로 표시
    from pytz import timezone
    KST = timezone('Asia/Seoul')
    current_time_kst = datetime.now(KST)
    current_date = current_time_kst.strftime('%Y-%m-%d %H:%M:%S KST')
    
    # 수집 소스 목록 생성
    sources = set()
    for entry in entries:
        sources.add(entry.get('feed_title', 'Unknown'))
    sources_list = ", ".join(sorted(sources))
    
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
            .badge {{
                display: inline-block;
                padding: 4px 12px;
                border-radius: 12px;
                font-size: 12px;
                font-weight: bold;
                margin-right: 8px;
            }}
            .badge-security {{
                background-color: #e74c3c;
                color: white;
            }}
            .badge-vulnerability {{
                background-color: #16a085;
                color: white;
            }}
            .feed-title {{
                color: #666;
                font-size: 14px;
            }}
            .entry-title {{
                font-size: 16px;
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
            <p style="font-size: 12px; margin-top: 15px;">수집 소스: {sources_list}</p>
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
        # 카테고리별 개수 계산
        news_count = sum(1 for e in entries if e.get('category') == '보안 뉴스')
        vuln_count = len(entries) - news_count
        
        html += f"""
        <div class="summary">
            <h2>📊 요약</h2>
            <p>총 <strong>{news_count}개 보안뉴스</strong>, <strong>{vuln_count}개 취약점</strong>을 찾았습니다. ({date_range})</p>
        </div>
        """
        
        # 제품 요약 테이블 추가
        product_table = generate_product_table(entries)
        if product_table:
            html += product_table

        # 섹션별로 항목 분류
        news_entries = [e for e in entries if e.get('category') == '보안 뉴스']
        kev_entries = [e for e in entries if '실제 악용' in e.get('category', '')]
        vuln_entries = [e for e in entries if e.get('category') not in ['보안 뉴스'] and '실제 악용' not in e.get('category', '')]
        
        # 섹션 1: 보안 뉴스
        if news_entries:
            html += """
            <div style="margin-top: 30px; padding: 15px; background-color: #fff3cd; border-left: 4px solid #ffc107; border-radius: 5px;">
                <h2 style="color: #856404; margin: 0; font-size: 20px;">📰 보안 뉴스</h2>
            </div>
            """
            for entry in news_entries:
                summary_text = entry.get('summary', '')
                if summary_text:
                    summary_text = re.sub('<[^<]+?>', '', summary_text)
                    if len(summary_text) > 300:
                        summary_text = summary_text[:300] + '...'
                
                html += f"""
            <div class="entry">
                <div class="entry-header">
                    <span class="badge badge-security">{entry['category']}</span>
                    <span class="feed-title">{entry['feed_title']}</span>
                </div>
                <div class="entry-title">
                    <a href="{entry['link']}" target="_blank">{entry['title']}</a>
                </div>
                <div class="entry-meta">
                    📅 {entry['published']}
                </div>
                <div class="entry-summary">
                    {summary_text if summary_text else '<em>요약 없음</em>'}
                </div>
            </div>
            """
        
        # 섹션 2: 실제 악용 (CISA KEV)
        if kev_entries:
            html += """
            <div style="margin-top: 30px; padding: 15px; background-color: #f8d7da; border-left: 4px solid #dc3545; border-radius: 5px;">
                <h2 style="color: #721c24; margin: 0; font-size: 20px;">⚠️ 실제 악용 중 (CISA KEV)</h2>
            </div>
            """
            for entry in kev_entries:
                summary_text = entry.get('summary', '')
                if summary_text:
                    summary_text = re.sub('<[^<]+?>', '', summary_text)
                    if len(summary_text) > 300:
                        summary_text = summary_text[:300] + '...'
                
                html += f"""
            <div class="entry">
                <div class="entry-header">
                    <span class="badge badge-vulnerability">{entry['category']}</span>
                    <span class="feed-title">{entry['feed_title']}</span>
                </div>
                <div class="entry-title">
                    <a href="{entry['link']}" target="_blank">{entry['title']}</a>
                </div>
                <div class="entry-meta">
                    📅 {entry['published']}
                </div>
                <div class="entry-summary">
                    {summary_text if summary_text else '<em>요약 없음</em>'}
                </div>
            </div>
            """
        
        # 섹션 3: CVE 취약점
        if vuln_entries:
            html += """
            <div style="margin-top: 30px; padding: 15px; background-color: #d1ecf1; border-left: 4px solid #17a2b8; border-radius: 5px;">
                <h2 style="color: #0c5460; margin: 0; font-size: 20px;">🔒 CVE 취약점</h2>
            </div>
            """
            for entry in vuln_entries:
                summary_text = entry.get('summary', '')
                if summary_text:
                    summary_text = re.sub('<[^<]+?>', '', summary_text)
                    if len(summary_text) > 300:
                        summary_text = summary_text[:300] + '...'
                
                html += f"""
            <div class="entry">
                <div class="entry-header">
                    <span class="badge badge-vulnerability">{entry['category']}</span>
                    <span class="feed-title">{entry['feed_title']}</span>
                </div>
                <div class="entry-title">
                    <a href="{entry['link']}" target="_blank">{entry['title']}</a>
                </div>
                <div class="entry-meta">
                    📅 {entry['published']}
                </div>
                <div class="entry-summary">
                    {summary_text if summary_text else '<em>요약 없음</em>'}
                </div>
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
    
    # KST 시간으로 표시
    current_time_kst = datetime.now(KST)
    
    print("=" * 80)
    print("보안 뉴스 RSS 피드 수집기")
    print("=" * 80)
    print(f"현재 날짜: {current_time_kst.strftime('%Y-%m-%d %H:%M:%S KST')}")
    date_range = "오늘" if args.days == 0 else f"최근 {args.days+1}일"
    print(f"수집 범위: {date_range}")
    print(f"CVSS 필터링: {MIN_CVSS_SCORE}점 이상만 표시")
    if args.debug:
        print("디버그 모드: 활성화")
    print("=" * 80)
    
    # SSL 경고 무시 (일부 사이트의 SSL 인증서 문제 회피)
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    # CISA KEV 목록 로드
    print("\n🔍 CISA KEV (실제 악용된 취약점) 목록 로드 중...")
    load_cisa_kev()
    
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
    
    # NVD API에서 CVE 정보 수집 (RSS 대신)
    print("\n\n🔍 NVD API에서 최신 CVE 수집 중...")
    print("=" * 80)
    nvd_cves = fetch_nvd_api(args.days, args.debug)
    all_entries.extend(nvd_cves)
    
    # CISA KEV에서 실제 악용 중인 CVE 수집 (30일 확장)
    print("\n\n⚠️  CISA KEV 실제 악용 CVE 수집 중 (최근 15일)...")
    print("=" * 80)
    try:
        url = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        vulnerabilities = data.get('vulnerabilities', [])
        
        # 최근 15일 이내 추가된 CVE만 필터링
        cutoff_date = (datetime.now(KST) - timedelta(days=15)).strftime('%Y-%m-%d')
        kev_count = 0
        
        for vuln in vulnerabilities:
            date_added = vuln.get('dateAdded', '')
            if date_added >= cutoff_date:
                cve_id = vuln.get('cveID', '')
                all_entries.append({
                    'category': '⚠️ 실제 악용 (CISA KEV)',
                    'feed_title': 'CISA Known Exploited Vulnerabilities',
                    'title': f"{cve_id} - {vuln.get('vulnerabilityName', 'Unknown')}",
                    'cve_id': cve_id,
                    'published': date_added,
                    'link': f"https://nvd.nist.gov/vuln/detail/{cve_id}",
                    'summary': f"{vuln.get('shortDescription', '')} | Required Action: {vuln.get('requiredAction', '')} | Due Date: {vuln.get('dueDate', '')}",
                    'product': f"{vuln.get('vendorProject', 'Unknown')} {vuln.get('product', '')}".strip(),
                    'vendor': vuln.get('vendorProject', 'Unknown'),
                    'in_kev': True,
                    'cvss_score': None  # KEV는 CVSS 별도 관리
                })
                kev_count += 1
        
        print(f"✅ 완료: 최근 15일 내 CISA KEV - {kev_count}개")
        
    except Exception as e:
        print(f"❌ CISA KEV 수집 실패: {e}")
    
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
