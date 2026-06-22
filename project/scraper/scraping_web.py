# library
import re
import requests
import json
from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup

DATE_PATTERN = re.compile(r'\d{4}-\d{2}-\d{2}')
BIDX_PATTERN = re.compile(r'bidx=(\d+)')


def parse_row(row, base_url):
    link = row.select_one('a[href*="bidx="]')
    if link is None:
        return None

    href = link.get('href', '')
    match = BIDX_PATTERN.search(href)
    if match is None:
        return None

    title = link.get_text(strip=True)
    if not title:
        return None

    date = None
    for td in row.find_all('td'):
        text = td.get_text(strip=True)
        date_match = DATE_PATTERN.search(text)
        if date_match:
            date = date_match.group(0)

    if date is None:
        return None

    return {
        'bidx': int(match.group(1)),
        'title': title,
        'date': date,
        'title_link': urljoin(base_url, href),
    }


def latest_notice(target_link, color='#ff0000', author_name='Slack Bot Notice'):
    html_text = requests.get(target_link, verify=False, timeout=30).text
    soup = BeautifulSoup(html_text, 'html.parser')
    rows = soup.select('table tbody tr')

    notices = []
    for row in rows:
        parsed = parse_row(row, target_link)
        if parsed is not None:
            notices.append(parsed)

    if not notices:
        raise ValueError(f"No notices parsed from {target_link}")

    latest = max(notices, key=lambda item: item['bidx'])
    return {
        'color': color,
        'author_name': author_name,
        'title': latest['title'],
        'title_link': latest['title_link'],
        'date': latest['date'],
        'bidx': latest['bidx'],
    }


class CreateAttachment():
    def __init__(self, target_link, color='#ff0000', author_name='Slack Bot Notice'):
        self.target_link = target_link
        self.color = color
        self.author_name = author_name

    def attachment(self):
        return latest_notice(self.target_link, self.color, self.author_name)


def load_config(path='./configuration.json'):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def is_same_notice(current, before):
    if current.get('bidx') is not None and before.get('bidx') is not None:
        return current['bidx'] == before['bidx']
    return current['title'] == before['title'] and current['date'] == before['date']


# main
if __name__ == "__main__":
    for candidate in (
        Path(__file__).resolve().parent.parent / 'configuration.json',
        Path('configuration.json'),
    ):
        if candidate.exists():
            config = load_config(str(candidate))
            break
    else:
        raise FileNotFoundError(
            "configuration.json not found. Copy format-configuration.json to configuration.json"
        )

    for source in config['sources']:
        print(f"\n=== {source['target_name']} ===")
        attachment = CreateAttachment(
            source['target_link'],
            color=source.get('color', '#ff0000'),
            author_name=source['target_name'],
        ).attachment()
        print(attachment)
