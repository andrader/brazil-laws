import requests
from bs4 import BeautifulSoup

def get_law_history(urn):
    url = "https://www.lexml.gov.br/busca/SRU"
    params = {
        "operation": "searchRetrieve",
        "version": "1.1",
        "query": f'urn="{urn}"',
        "maximumRecords": "100"
    }
    response = requests.get(url, params=params)
    print(f"Status Code: {response.status_code}")
    print(f"URL: {response.url}")
    return response.text

if __name__ == "__main__":
    urn = "urn:lex:br:federal:constituicao:1988-10-05"
    xml_content = get_law_history(urn)
    print(xml_content[:2000]) # Print first 2000 chars
