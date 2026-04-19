import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime

def get_amendments_list():
    """
    Scrapes the list of Constitutional Amendments (ECs) from the Planalto portal.
    Returns a list of dictionaries with 'number', 'year', 'url', and 'date'.
    """
    url = "https://www.planalto.gov.br/ccivil_03/constituicao/Emendas/Emc/quadro_emc.htm"
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    response = requests.get(url, headers=headers)
    response.encoding = 'iso-8859-1'
    soup = BeautifulSoup(response.content, 'html.parser')
    
    amendments = []
    
    # The table contains links like emc138.htm
    # We want to find all links that match emc\d+.htm
    links = soup.find_all('a', href=re.compile(r'emc\d+\.htm'))
    
    for link in links:
        href = link.get('href')
        number = re.search(r'emc(\d+)\.htm', href).group(1)
        
        # To get the date, we might need to visit the link or find it in the table
        # For the POC, let's just collect the URLs for now.
        # We can also find the year from the text in the table if we parse it carefully.
        
        full_url = f"https://www.planalto.gov.br/ccivil_03/constituicao/Emendas/Emc/{href}"
        
        amendments.append({
            'number': int(number),
            'url': full_url,
            'filename': href
        })
        
    # Sort by number (ascending)
    amendments.sort(key=lambda x: x['number'])
    
    return amendments

def get_amendment_details(amendment_url):
    """
    Fetches the specific date of an amendment by visiting its page.
    """
    headers = {'User-Agent': 'Mozilla/5.0'}
    response = requests.get(amendment_url, headers=headers)
    response.encoding = 'iso-8859-1'
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Look for a date in the text (e.g., "5 de outubro de 1988" or "15 de dezembro de 1992")
    # Usually it's at the end or in the header.
    text = soup.get_text()
    
    # Simple regex for Brazilian dates
    months = {
        'janeiro': 1, 'fevereiro': 2, 'março': 3, 'marco': 3, 'abril': 4, 'maio': 5, 'junho': 6,
        'julho': 7, 'agosto': 8, 'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12
    }
    
    # Pre-process text to remove common noises and handle encodings
    text_clean = text.lower().replace('\n', ' ').replace('\r', ' ')
    
    # Try multiple regex patterns
    patterns = [
        r'(\d{1,2})\s+de\s+([a-zç]+)\s+de\s+(\d{4})',
        r'promulgada\s+em\s+(\d{1,2})\s+de\s+([a-zç]+)\s+de\s+(\d{4})'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text_clean)
        if match:
            day = int(match.group(1))
            month_name = match.group(2)
            month = months.get(month_name)
            year = int(match.group(3))
            if month:
                return datetime(year, month, day)
            
    return None

if __name__ == "__main__":
    print("Fetching amendments list...")
    list_ec = get_amendments_list()
    print(f"Found {len(list_ec)} amendments.")
    
    # Get first 5 for testing
    for ec in list_ec[:5]:
        date = get_amendment_details(ec['url'])
        print(f"EC {ec['number']}: {date.strftime('%Y-%m-%d') if date else 'Unknown Date'}")
