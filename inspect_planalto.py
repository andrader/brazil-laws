import requests
import re
from bs4 import BeautifulSoup

url = "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm"
headers = {'User-Agent': 'Mozilla/5.0'}
response = requests.get(url, headers=headers)
response.encoding = 'iso-8859-1'
print(f"Status Code: {response.status_code}")
print(f"Content Length: {len(response.text)}")
print("First 1000 chars:")
print(response.text[:1000])

soup = BeautifulSoup(response.content, 'html.parser')
links = soup.find_all('a')
print(f"Total links found: {len(links)}")
for link in links[:20]:
    print(f"Text: {link.get_text().strip()} | Href: {link.get('href')}")
