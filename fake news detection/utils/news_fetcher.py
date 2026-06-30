import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import re

def fetch_google_news(country_name, query=None):
    """
    Fetches the latest news headlines from Google News RSS feed for a given country.
    If query is provided, searches Google News RSS for that query.
    Returns a list of dicts: [{'title', 'link', 'pub_date', 'source', 'description'}]
    """
    # Build search query
    if country_name.lower() == 'world':
        url = "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"
    elif query:
        q = f"{query} location:\"{country_name}\""
        encoded_q = urllib.parse.quote(q)
        url = f"https://news.google.com/rss/search?q={encoded_q}&hl=en-US&gl=US&ceid=US:en"
    else:
        q = f"location:\"{country_name}\""
        encoded_q = urllib.parse.quote(q)
        url = f"https://news.google.com/rss/search?q={encoded_q}&hl=en-US&gl=US&ceid=US:en"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as response:
            xml_data = response.read()
            
        root = ET.fromstring(xml_data)
        articles = []
        
        for item in root.findall('.//item')[:15]:  # Limit to 15 articles for UI responsiveness
            title = item.find('title').text if item.find('title') is not None else ""
            link = item.find('link').text if item.find('link') is not None else ""
            pub_date = item.find('pubDate').text if item.find('pubDate') is not None else ""
            description = item.find('description').text if item.find('description') is not None else ""
            
            # Google News title format is usually: "Article Title - Source Name"
            source = "Google News"
            if " - " in title:
                parts = title.rsplit(" - ", 1)
                title = parts[0]
                source = parts[1]
                
            # Clean description HTML tags
            clean_desc = re.sub(r'<[^>]*>', '', description)
            
            articles.append({
                'title': title,
                'link': link,
                'pub_date': pub_date,
                'source': source,
                'description': clean_desc
            })
            
        return articles
    except Exception as e:
        print(f"Error fetching news: {e}")
        return []
