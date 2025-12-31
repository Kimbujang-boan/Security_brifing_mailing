"""Test CISA KEV inclusion in product table"""
import sys
sys.path.insert(0, r'c:\Netx_GAI_Work_Style\Security_RSS_collecting')

from rss_collector import generate_product_table, MIN_CVSS_SCORE

# Test data
test_entries = [
    # NVD CVE (has CVSS)
    {
        'category': 'Vulnerability News',
        'cvss_score': 8.5,
        'product': 'Apache HTTP Server',
        'cve_id': 'CVE-2024-1234',
        'in_kev': False
    },
    # CISA KEV (no CVSS)
    {
        'category': 'Actively Exploited (CISA KEV)',
        'cvss_score': None,
        'product': 'Microsoft Exchange Server',
        'cve_id': 'CVE-2024-5678',
        'in_kev': True
    },
    # Security News (no CVSS, not KEV) - should NOT be included
    {
        'category': 'Security News',
        'cvss_score': None,
        'product': 'Some News',
        'cve_id': None,
        'in_kev': False
    }
]

print("=" * 80)
print("Product Table Generation Test")
print("=" * 80)
print(f"MIN_CVSS_SCORE: {MIN_CVSS_SCORE}")
print(f"\nTest entries: {len(test_entries)}")

for idx, entry in enumerate(test_entries, 1):
    cvss = entry.get('cvss_score')
    in_kev = entry.get('in_kev', False)
    product = entry.get('product')
    
    # Check condition
    should_include = (cvss and cvss >= MIN_CVSS_SCORE) or in_kev
    
    print(f"\n{idx}. {product}")
    print(f"   CVSS: {cvss}")
    print(f"   in_kev: {in_kev}")
    print(f"   Should include: {'YES' if should_include else 'NO'}")

print("\n" + "=" * 80)
print("Generating product table...")
print("=" * 80)

table_html = generate_product_table(test_entries)

if table_html:
    print("SUCCESS: Table generated!")
    # Extract product names from HTML
    import re
    products_in_table = re.findall(r'<td[^>]*>([^<]+)</td>', table_html)
    print(f"\nProducts in table ({len(products_in_table)//4}):")
    for i in range(0, len(products_in_table), 4):
        product_name = products_in_table[i]
        cve_count = products_in_table[i+1]
        cvss_value = products_in_table[i+2]
        kev_status = products_in_table[i+3]
        print(f"  - {product_name}: {cve_count} CVEs, CVSS={cvss_value}, KEV={kev_status}")
else:
    print("FAILED: Table is empty!")

print("\n" + "=" * 80)
print("Test completed")
print("=" * 80)
