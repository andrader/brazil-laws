import requests
from bs4 import BeautifulSoup
import re
import json
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin

def get_law_date(law_url, retries=3):
    """
    Fetches the specific date of a law by visiting its page.
    """
    if not law_url or '#' in law_url:
        law_url = law_url.split('#')[0]
        
    headers = {'User-Agent': 'Mozilla/5.0'}
    for attempt in range(retries):
        try:
            response = requests.get(law_url, headers=headers, timeout=15)
            response.encoding = response.apparent_encoding or 'iso-8859-1'
            soup = BeautifulSoup(response.content, 'html.parser')
            
            text = soup.get_text()
            
            months = {
                'janeiro': 1, 'fevereiro': 2, 'março': 3, 'marco': 3, 'abril': 4, 'maio': 5, 'junho': 6,
                'julho': 7, 'agosto': 8, 'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12
            }
            
            text_clean = text.lower().replace('\xa0', ' ').replace('\n', ' ').replace('\r', ' ')
            
            # Look for dates like "31 de março de 1992"
            pattern = r'(\d{1,2})\s+de\s+([a-zç]+)\s+de\s+(\d{4})'
            matches = list(re.finditer(pattern, text_clean))
            
            if matches:
                brasília_match = re.search(r'brasília\s*,', text_clean)
                if brasília_match:
                    for m in matches:
                        if m.start() > brasília_match.start():
                            day = int(m.group(1))
                            month_name = m.group(2)
                            month = months.get(month_name)
                            year = int(m.group(3))
                            if month:
                                return f"{year}-{month:02d}-{day:02d}"
                
                for m in matches:
                    day = int(m.group(1))
                    month_name = m.group(2)
                    month = months.get(month_name)
                    year = int(m.group(3))
                    if month and 1800 < year < 2100:
                         return f"{year}-{month:02d}-{day:02d}"

            return None
        except Exception as e:
            if attempt == retries - 1:
                print(f"Error fetching {law_url}: {e}")
            else:
                continue
    return None

def scrape_civil_code_amendments():
    url = "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm"
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    print(f"Fetching Civil Code from {url}...")
    response = requests.get(url, headers=headers)
    response.encoding = 'iso-8859-1'
    soup = BeautifulSoup(response.content, 'html.parser')
    
    amendments = {}
    
    # Find all links
    links = soup.find_all('a', href=True)
    
    for link in links:
        text = link.get_text().strip()
        # Handle encoding mess: replace 'ş' with 'º' or just handle it in regex
        text = text.replace('ş', 'º').replace('ŕs', 'às')
        
        href = link.get('href')
        
        # We want to match things like "Lei nº 13.146, de 2015" or "Lei 13.146/2015"
        # The text often has newlines or multiple spaces
        text_norm = re.sub(r'\s+', ' ', text)
        
        match = re.search(r'(Lei|Decreto-Lei|Del|Decreto|Dlp)\s*(?:nº|n\.º|º)?\s*([\d\.]+)\s*,\s*(?:de\s*)?(\d{4})', text_norm, re.IGNORECASE)
        
        if not match:
             # Try another common pattern: Lei 13.146/2015
             match = re.search(r'(Lei|Decreto-Lei|Del|Decreto|Dlp)\s*(?:nº|n\.º|º)?\s*([\d\.]+)/(\d{4})', text_norm, re.IGNORECASE)

        if match:
            law_type = match.group(1).title()
            if law_type == 'Del': law_type = 'Decreto-Lei'
            law_number = match.group(2).replace('.', '')
            law_year = match.group(3)
            law_id = f"{law_type} {law_number}/{law_year}"
            
            # Filter out the Civil Code itself
            if law_number == '10406' and law_year == '2002':
                continue
                
            if law_id not in amendments:
                full_url = urljoin(url, href)
                # Remove fragment
                full_url = full_url.split('#')[0]
                
                amendments[law_id] = {
                    'name': law_id,
                    'number': law_number,
                    'year': law_year,
                    'url': full_url
                }

    print(f"Found {len(amendments)} potential modifying laws.")
    
    amendments_list = list(amendments.values())
    results = []
    
    print("Fetching dates for each law in parallel...")
    with ThreadPoolExecutor(max_workers=10) as executor:
        future_to_law = {executor.submit(get_law_date, law['url']): law for law in amendments_list}
        
        for future in as_completed(future_to_law):
            law = future_to_law[future]
            try:
                date = future.result()
                results.append({
                    "name": law['name'],
                    "number": law['number'],
                    "year": law['year'],
                    "date": date,
                    "url": law['url']
                })
                if len(results) % 10 == 0:
                    print(f"Progress: {len(results)}/{len(amendments_list)}")
            except Exception as exc:
                print(f"{law['name']} generated an exception: {exc}")
                results.append({
                    "name": law['name'],
                    "number": law['number'],
                    "year": law['year'],
                    "date": None,
                    "url": law['url']
                })

    # Sort by date
    results.sort(key=lambda x: (x['date'] or '9999-99-99', x['name']))
    
    os.makedirs('data', exist_ok=True)
    
    output_path = 'data/civil_code_amendments.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
        
    print(f"Saved {len(results)} results to {output_path}")
    
    missing = [r['name'] for r in results if r['date'] is None]
    if missing:
        print(f"Warning: Missing dates for: {missing}")
    else:
        print("All dates fetched successfully!")

if __name__ == "__main__":
    scrape_civil_code_amendments()
