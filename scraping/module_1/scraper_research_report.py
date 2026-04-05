import requests
from bs4 import BeautifulSoup
import urllib.parse
import csv
import time
import random
import logging
import os
import re

# ================= Configuration =================
START_YEAR = 2555
END_YEAR = 2569

OUTPUT_CSV = 'hitap_research_report.csv'
LOG_FILE = 'scraping_error.log'

USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
HEADERS = {'User-Agent': USER_AGENT}

# ================= Logging Setup =================
logger = logging.getLogger('ResearchReportScraper')
logger.setLevel(logging.INFO)

formatter = logging.Formatter('[%(asctime)s] %(levelname)s - %(message)s')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(BASE_DIR, LOG_FILE)
CSV_PATH = os.path.join(BASE_DIR, OUTPUT_CSV)

fh = logging.FileHandler(LOG_PATH, encoding='utf-8')
fh.setFormatter(formatter)
logger.addHandler(fh)

ch = logging.StreamHandler()
ch.setFormatter(formatter)
logger.addHandler(ch)

# ================= Helpers =================
def clean_researcher_name(text):
    text = text.strip()
    # Replace newlines and excessive whitespace with single space
    text = re.sub(r'[\n\r]+', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def fetch_with_retry(session, url, desc=""):
    for attempt in range(1, 4):
        try:
            resp = session.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            resp.encoding = 'utf-8' # Force correct encoding
            return resp
        except requests.RequestException as e:
            logger.warning(f"{desc}: Attempt {attempt}/3 failed - {e}")
            if attempt < 3:
                time.sleep(2)
    logger.error(f"{desc}: Failed to fetch after 3 attempts.")
    return None

# ================= Main =================
def scrape_research_report():
    logger.info("Starting HITAP Research Report (Module 1) 2-Level Scraping...")
    
    csv_headers = ['year', 'published_date', 'title', 'researcher', 'detail_url', 'download_url']
    
    with open(CSV_PATH, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=csv_headers)
        writer.writeheader()
        
        with requests.Session() as session:
            for year in range(START_YEAR, END_YEAR + 1):
                page = 1
                logger.info(f"=== Fetching Research Reports for Year: {year} ===")
                
                while True:
                    list_url = f'https://www.hitap.net/th/research-report/?years={year}&pp={page}'
                    resp = fetch_with_retry(session, list_url, f"Year {year} | Page {page} (List)")
                    
                    if not resp:
                        break
                        
                    soup = BeautifulSoup(resp.text, 'html.parser')
                    cards = soup.find_all('div', class_='card')
                    
                    if not cards:
                        logger.info(f"Year {year} | Page {page}: No cards found. Moving to next year.")
                        break
                        
                    logger.info(f"Year {year} | Page {page}: Found {len(cards)} cards.")
                    
                    for card in cards:
                        # ------ Level 1 Extraction ------
                        edition_elem = card.find('div', class_='edition')
                        published_date = edition_elem.text.strip() if edition_elem else "N/A"
                        
                        title_elem = card.find('div', class_='title')
                        title = title_elem.text.strip() if title_elem else "N/A"
                        
                        download_url = "N/A"
                        a_tags = card.find_all('a', href=True)
                        for a in a_tags:
                            href = a['href']
                            if href.startswith('/wp-json/doc/v1/dl'):
                                download_url = urllib.parse.urljoin('https://www.hitap.net', href)
                                break
                        
                        detail_url = "N/A"
                        # Search for the invisible absolute cover link using its explicit inline style pattern
                        detail_a = card.find('a', style=lambda s: s and 'z-index: 1' in s and 'position: absolute' in s)
                        if detail_a and detail_a.has_attr('href'):
                            detail_url = urllib.parse.urljoin('https://www.hitap.net', detail_a['href'])
                        
                        # ------ Level 2 Extraction ------
                        researcher = "N/A"
                        if detail_url != "N/A":
                            # Apply Rate Limiting explicitly before deep diving inner loop
                            time.sleep(random.uniform(1, 2)) 
                            
                            detail_resp = fetch_with_retry(session, detail_url, f"Detail Fetch: {detail_url}")
                            if detail_resp:
                                detail_soup = BeautifulSoup(detail_resp.text, 'html.parser')
                                
                                # Search for the researcher nested inside the context of h4 header
                                h4 = detail_soup.find('h4', string=lambda text: text and 'งานวิจัยที่เกี่ยวข้อง' in text)
                                if h4:
                                    container = h4.find_parent('div', class_='container')
                                    if container:
                                        researcher_elems = container.find_all('div', class_='researcher-name')
                                        if researcher_elems:
                                            names = [clean_researcher_name(elem.text) for elem in researcher_elems if elem.text.strip()]
                                            
                                            # Join with | if multiple names are present
                                            researcher = " | ".join(names) if names else "N/A"
                                            
                        writer.writerow({
                            'year': year,
                            'published_date': published_date,
                            'title': title,
                            'researcher': researcher,
                            'detail_url': detail_url,
                            'download_url': download_url
                        })
                        
                        logger.info(f"Processed report: {title[:30]}...")
                        time.sleep(random.uniform(1, 2)) # Delay before next card processing
                    
                    page += 1

    logger.info("Research Report (Module 1) Scraping Completed!")

if __name__ == '__main__':
    scrape_research_report()
