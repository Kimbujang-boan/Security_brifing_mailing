"""CISA KEV 제품 테이블 포함 테스트"""
import sys
sys.path.insert(0, r'c:\Netx_GAI_Work_Style\Security_RSS_collecting')

from rss_collector import generate_product_table, MIN_CVSS_SCORE

# 테스트 데이터
test_entries = [
    # NVD CVE (CVSS 있음)
    {
        'category': '취약점 뉴스',
        'cvss_score': 8.5,
        'product': 'Apache HTTP Server',
        'cve_id': 'CVE-2024-1234',
        'in_kev': False
    },
    # CISA KEV (CVSS 없음)
    {
        'category': '⚠️ 실제 악용 (CISA KEV)',
        'cvss_score': None,
        'product': 'Microsoft Exchange Server',
        'cve_id': 'CVE-2024-5678',
        'in_kev': True
    },
    # 보안 뉴스 (CVSS 없음, KEV 아님) - 포함 안 되어야 함
    {
        'category': '보안 뉴스',
        'cvss_score': None,
        'product': 'Some News',
        'cve_id': None,
        'in_kev': False
    }
]

print("=" * 80)
print("제품 테이블 생성 테스트")
print("=" * 80)
print(f"MIN_CVSS_SCORE: {MIN_CVSS_SCORE}")
print(f"\n테스트 항목 수: {len(test_entries)}")

for idx, entry in enumerate(test_entries, 1):
    cvss = entry.get('cvss_score')
    in_kev = entry.get('in_kev', False)
    product = entry.get('product')
    
    # 조건 확인
    should_include = (cvss and cvss >= MIN_CVSS_SCORE) or in_kev
    
    print(f"\n{idx}. {product}")
    print(f"   CVSS: {cvss}")
    print(f"   in_kev: {in_kev}")
    print(f"   포함 여부: {'✅ YES' if should_include else '❌ NO'}")

print("\n" + "=" * 80)
print("제품 테이블 생성 중...")
print("=" * 80)

table_html = generate_product_table(test_entries)

if table_html:
    print("✅ 테이블 생성 성공!")
    # HTML에서 제품명 추출
    import re
    products_in_table = re.findall(r'<td[^>]*>([^<]+)</td>', table_html)
    print(f"\n테이블에 포함된 제품 ({len(products_in_table)//4}개):")
    for i in range(0, len(products_in_table), 4):
        print(f"  - {products_in_table[i]}")
else:
    print("❌ 테이블이 비어 있습니다!")

print("\n" + "=" * 80)
