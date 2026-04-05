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

OUTPUT_CSV = 'hitap_policy_brief_data.csv'
LOG_FILE = 'scraping_error.log'

USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
HEADERS = {'User-Agent': USER_AGENT}

# ================= Logging Setup =================
logger = logging.getLogger('PolicyBriefScraper')
logger.setLevel(logging.INFO)

formatter = logging.Formatter('[%(asctime)s] %(levelname)s - %(message)s')

# Ensure output into the current directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(BASE_DIR, LOG_FILE)
CSV_PATH = os.path.join(BASE_DIR, OUTPUT_CSV)

# File Handler
fh = logging.FileHandler(LOG_PATH, encoding='utf-8')
fh.setFormatter(formatter)
logger.addHandler(fh)

# Console Handler
ch = logging.StreamHandler()
ch.setFormatter(formatter)
logger.addHandler(ch)

# ================= Data Cleaning Helpers =================
def clean_researcher(text):
    if not text:
        return "N/A"
    # Remove the prefix
    text = re.sub(r'โดย\s*:', '', text)
    # Split by newlines to handle each part
    parts = re.split(r'[\n\r]+', text)
    
    cleaned_parts = []
    for p in parts:
        # Strip trailing/leading spaces
        p = p.strip()
        # Replace multiple inner spaces with single space
        p = re.sub(r'\s+', ' ', p)
        # Handle cases where multiple names might have been on the same line joined by comma but with extra spaces
        if p:
            cleaned_parts.append(p)
    
    # Return string joined by comma
    # If they already had a comma inside, ensure we don't have ", ,"
    final = ", ".join(cleaned_parts)
    # Clean up double commas just in case
    final = re.sub(r'\s*,\s*', ', ', final)
    return final.strip(' ,')

# ================= Main Scraping Logic =================
def scrape_policy_brief():
    logger.info("Starting HITAP Policy Brief scraping process...")
    
    csv_headers = ['year', 'edition', 'title', 'researcher', 'download_url']
    
    with open(CSV_PATH, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=csv_headers)
        writer.writeheader()
        
        with requests.Session() as session:
            for year in range(START_YEAR, END_YEAR + 1):
                page = 1
                logger.info(f"--- Fetching Policy Briefs for Year: {year} ---")
                
                while True:
                    url = f'https://www.hitap.net/th/policy-brief/?years={year}&pp={page}'
                    
                    # Request & Rate Limiting with Retry Mechanism
                    success = False
                    resp = None
                    for attempt in range(1, 4):
                        try:
                            resp = session.get(url, headers=HEADERS, timeout=10)
                            resp.raise_for_status()
                            success = True
                            break
                        except requests.RequestException as e:
                            logger.warning(f"Year {year} | Page {page}: Attempt {attempt}/3 failed - {e}")
                            if attempt < 3:
                                time.sleep(2)
                            
                    if not success or resp is None:
                        logger.error(f"Year {year} | Page {page}: Failed to fetch after 3 attempts. Skipping this page.")
                        break # Skip to next loop (page) or Year
                    
                    resp.encoding = 'utf-8' # force utf-8
                    soup = BeautifulSoup(resp.text, 'html.parser')
                    
                    cards = soup.find_all('div', class_='card')
                    
                    # Break Condition: If no cards are found, end pagination for this year
                    if not cards:
                        logger.info(f"Year {year} | Page {page}: No cards found. Moving to next year.")
                        break
                        
                    logger.info(f"Year {year} | Page {page}: Found {len(cards)} cards. Extracting...")
                    
                    for card in cards:
                        # Extract edition
                        edition_elem = card.find('div', class_='edition')
                        edition = edition_elem.text.strip() if edition_elem else "N/A"
                        
                        # Extract title
                        title_elem = card.find('div', class_='title')
                        title = title_elem.text.strip() if title_elem else "N/A"
                        
                        # Extract researcher
                        researcher_elem = card.find('div', class_='researcher')
                        if researcher_elem:
                            researcher = clean_researcher(researcher_elem.text)
                        else:
                            researcher = "N/A"
                            
                        # Extract download URL
                        download_url = "N/A"
                        a_tags = card.find_all('a', href=True)
                        for a in a_tags:
                            href = a['href']
                            if href.startswith('/wp-json/doc/v1/dl'):
                                download_url = urllib.parse.urljoin('https://www.hitap.net', href)
                                break
                        
                        # Write row
                        writer.writerow({
                            'year': year,
                            'edition': edition,
                            'title': title,
                            'researcher': researcher,
                            'download_url': download_url
                        })
                    
                    # Rate Limiting between pages
                    time.sleep(random.uniform(1, 3))
                    
                    # Go to next page
                    page += 1

    logger.info("Policy Brief Scraping Completed!")

if __name__ == '__main__':
    scrape_policy_brief()
