"""
Website Crawler Module
Crawls websites and extracts content for AI training.
Supports Shopify, WooCommerce, and general websites.
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
import time
import re


class WebsiteCrawler:
    """Crawls websites and extracts relevant content."""
    
    def __init__(self, max_pages: int = 50, delay: float = 1.0):
        """
        Initialize the crawler.
        
        Args:
            max_pages: Maximum number of pages to crawl
            delay: Delay between requests in seconds
        """
        self.max_pages = max_pages
        self.delay = delay
        self.visited_urls = set()
        
    def crawl_website(self, url: str) -> List[Dict[str, str]]:
        """
        Crawl a website and extract content.
        
        Args:
            url: Starting URL to crawl
            
        Returns:
            List of dictionaries containing page data
        """
        print(f"Starting crawl of {url}")
        
        base_url = self._get_base_url(url)
        pages_to_visit = [url]
        crawled_data = []
        
        while pages_to_visit and len(self.visited_urls) < self.max_pages:
            current_url = pages_to_visit.pop(0)
            
            if current_url in self.visited_urls:
                continue
                
            try:
                page_data = self._crawl_page(current_url, base_url)
                if page_data:
                    crawled_data.append(page_data)
                    self.visited_urls.add(current_url)
                    
                    # Add new links to visit
                    for link in page_data.get('links', []):
                        if link not in self.visited_urls and link not in pages_to_visit:
                            pages_to_visit.append(link)
                
                time.sleep(self.delay)
                
            except Exception as e:
                print(f"Error crawling {current_url}: {str(e)}")
                continue
        
        print(f"Crawled {len(crawled_data)} pages")
        return crawled_data
    
    def _crawl_page(self, url: str, base_url: str) -> Optional[Dict[str, str]]:
        """Crawl a single page and extract content."""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'lxml')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Extract title
            title = soup.find('title')
            title = title.get_text().strip() if title else ""
            
            # Extract meta description
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            description = meta_desc.get('content', '') if meta_desc else ""
            
            # Extract main content
            content = self._extract_content(soup)
            
            # Extract product information if available (Shopify/WooCommerce)
            product_info = self._extract_product_info(soup)
            
            # Extract internal links
            links = self._extract_links(soup, base_url)
            
            return {
                'url': url,
                'title': title,
                'description': description,
                'content': content,
                'product_info': product_info,
                'links': links
            }
            
        except Exception as e:
            print(f"Error processing {url}: {str(e)}")
            return None
    
    def _extract_content(self, soup: BeautifulSoup) -> str:
        """Extract main content from the page."""
        # Try to find main content areas
        main_content = soup.find('main') or soup.find('article') or soup.find('div', class_=re.compile(r'content|main'))
        
        if main_content:
            text = main_content.get_text(separator='\n', strip=True)
        else:
            # Fallback to body
            body = soup.find('body')
            text = body.get_text(separator='\n', strip=True) if body else ""
        
        # Clean up whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = re.sub(r' +', ' ', text)
        
        return text.strip()
    
    def _extract_product_info(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract product information from e-commerce pages."""
        product_info = {}
        
        # Shopify detection
        if soup.find('meta', attrs={'name': 'shopify-checkout-api-token'}):
            product_info['platform'] = 'Shopify'
            
            # Extract product details
            product_title = soup.find('h1', class_=re.compile(r'product.*title', re.I))
            if product_title:
                product_info['product_title'] = product_title.get_text().strip()
            
            product_price = soup.find('span', class_=re.compile(r'price', re.I))
            if product_price:
                product_info['price'] = product_price.get_text().strip()
            
            product_desc = soup.find('div', class_=re.compile(r'product.*description', re.I))
            if product_desc:
                product_info['product_description'] = product_desc.get_text().strip()
        
        # WooCommerce detection
        elif soup.find('body', class_=re.compile(r'woocommerce', re.I)):
            product_info['platform'] = 'WooCommerce'
            
            # Extract product details
            product_title = soup.find('h1', class_='product_title')
            if product_title:
                product_info['product_title'] = product_title.get_text().strip()
            
            product_price = soup.find('span', class_='woocommerce-Price-amount')
            if product_price:
                product_info['price'] = product_price.get_text().strip()
            
            product_desc = soup.find('div', class_='woocommerce-product-details__short-description')
            if product_desc:
                product_info['product_description'] = product_desc.get_text().strip()
        
        # Generic product detection
        else:
            product_schema = soup.find('script', type='application/ld+json')
            if product_schema and 'Product' in product_schema.string:
                product_info['platform'] = 'Generic'
                # Could parse JSON-LD here for structured data
        
        return product_info
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract internal links from the page."""
        links = []
        
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            full_url = urljoin(base_url, href)
            
            # Only include links from the same domain
            if self._is_same_domain(full_url, base_url):
                # Skip common non-content pages
                if not any(x in full_url.lower() for x in ['#', 'javascript:', 'mailto:', '.pdf', '.jpg', '.png', '.gif']):
                    links.append(full_url)
        
        return list(set(links))[:20]  # Limit to 20 links per page
    
    def _get_base_url(self, url: str) -> str:
        """Get the base URL from a full URL."""
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"
    
    def _is_same_domain(self, url1: str, url2: str) -> bool:
        """Check if two URLs are from the same domain."""
        return urlparse(url1).netloc == urlparse(url2).netloc
