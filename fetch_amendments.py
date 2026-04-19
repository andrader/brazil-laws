import requests
from bs4 import BeautifulSoup
import re
import json
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

def get_amendments_list():
    """
    Scrapes the list of Constitutional Amendments (ECs) from the Planalto portal.
    """
    url = "https://www.planalto.gov.br/ccivil_03/constituicao/Emendas/Emc/quadro_emc.htm"
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    print(f"Fetching main list from {url}...")
    response = requests.get(url, headers=headers)
    response.encoding = 'iso-8859-1'
    soup = BeautifulSoup(response.content, 'html.parser')
    
    amendments = []
    
    # The table contains links like emc138.htm
    # Some links might be uppercase or have different formats.
    links = soup.find_all('a', href=re.compile(r'emc\d+\.htm', re.IGNORECASE))
    
    seen_numbers = set()
    for link in links:
        href = link.get('href')
        match = re.search(r'emc(\d+)\.htm', href, re.IGNORECASE)
        if not match:
            continue
            
        number = int(match.group(1))
        if number in seen_numbers:
            continue
        seen_numbers.add(number)
        
        full_url = f"https://www.planalto.gov.br/ccivil_03/constituicao/Emendas/Emc/{href}"
        
        amendments.append({
            'number': number,
            'url': full_url
        })
        
    print(f"Found {len(amendments)} unique amendments in the list.")
    return amendments

def get_amendment_date(amendment_url, retries=3):
    """
    Fetches the specific date of an amendment by visiting its page.
    """
    headers = {'User-Agent': 'Mozilla/5.0'}
    for attempt in range(retries):
        try:
            response = requests.get(amendment_url, headers=headers, timeout=15)
            response.encoding = 'iso-8859-1'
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
                # Usually the date after "Brasília" or the last date in the document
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
                
                # Fallback to the last match
                m = matches[-1]
                day = int(m.group(1))
                month_name = m.group(2)
                month = months.get(month_name)
                year = int(m.group(3))
                if month:
                    return f"{year}-{month:02d}-{day:02d}"
            return None
        except Exception as e:
            if attempt == retries - 1:
                print(f"Error fetching {amendment_url} after {retries} attempts: {e}")
            else:
                continue
    return None

def main():
    amendments = get_amendments_list()
    
    results = []
    
    print("Fetching dates for each amendment in parallel...")
    with ThreadPoolExecutor(max_workers=5) as executor:
        future_to_amendment = {executor.submit(get_amendment_date, am['url']): am for am in amendments}
        
        for future in as_completed(future_to_amendment):
            am = future_to_amendment[future]
            try:
                date = future.result()
                results.append({
                    "number": am['number'],
                    "date": date,
                    "url": am['url']
                })
                if len(results) % 20 == 0:
                    print(f"Progress: {len(results)}/{len(amendments)}")
            except Exception as exc:
                print(f"EC {am['number']} generated an exception: {exc}")
                results.append({
                    "number": am['number'],
                    "date": None,
                    "url": am['url']
                })

    # Sort by number
    results.sort(key=lambda x: x['number'])
    
    # Save to JSON
    output_path = 'data/constitution_amendments.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
        
    print(f"Saved {len(results)} results to {output_path}")
    
    # Check for missing dates
    missing = [r['number'] for r in results if r['date'] is None]
    if missing:
        print(f"Warning: Missing dates for ECs: {missing}")
    else:
        print("All dates fetched successfully!")

if __name__ == "__main__":
    main()
