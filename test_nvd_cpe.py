"""
NVD API CPE 테스트 스크립트
"""
import requests
import json
from datetime import datetime, timedelta

# 날짜 범위 설정
end_date = datetime.now()
start_date = end_date - timedelta(days=3)

# NVD API 2.0 endpoint
url = "https://services.nvd.nist.gov/rest/json/cves/2.0"
params = {
    'pubStartDate': start_date.strftime('%Y-%m-%dT00:00:00.000'),
    'pubEndDate': end_date.strftime('%Y-%m-%dT23:59:59.999'),
    'resultsPerPage': 3
}

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

print("NVD API 호출 중...")
try:
    response = requests.get(url, params=params, headers=headers, timeout=30, verify=False)
    response.raise_for_status()
    
    data = response.json()
    
    print(f"\n총 CVE 수: {data.get('totalResults', 0)}")
    print(f"받은 CVE 수: {len(data.get('vulnerabilities', []))}\n")
    
    for idx, vuln in enumerate(data.get('vulnerabilities', [])[:2], 1):
        cve = vuln.get('cve', {})
        cve_id = cve.get('id', 'Unknown')
        
        print(f"=== CVE #{idx}: {cve_id} ===")
        
        # configurations 구조 확인
        configurations = cve.get('configurations', [])
        print(f"Configurations 개수: {len(configurations)}")
        
        if configurations:
            print(f"첫 번째 configuration 구조:")
            print(json.dumps(configurations[0], indent=2)[:500])
        else:
            print("❌ configurations 없음!")
        
        print("\n")

except Exception as e:
    print(f"오류 발생: {e}")
