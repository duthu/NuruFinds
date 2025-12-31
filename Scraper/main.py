from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import pandas as pd
import scrapy
from scrapy.crawler import CrawlerProcess
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
import re
import html
import json

def update_url_parameter(url, param_name, new_value):
    # 1. Break the URL into 6 components
    url_parts = list(urlparse(url))

    # 2. Parse the query string into a dictionary
    query_dict = parse_qs(url_parts[4])

    # 3. Update the specific parameter
    query_dict[param_name] = [new_value]

    # 4. Re-encode the query string (handles spaces, symbols, etc.)
    url_parts[4] = urlencode(query_dict, doseq=True)

    # 5. Reassemble the URL
    return urlunparse(url_parts)

class RawHtmlSpider(scrapy.Spider):
    name = "html_getter"

    def __init__(self, url=None, search_urls=None, filename="output.html", search_keyword="HP", *args, **kwargs):
        super(RawHtmlSpider, self).__init__(*args, **kwargs)
        self.start_urls = search_urls
        self.filename = filename
        self.html_content = ""
        self.search_keyword = search_keyword.lower()

        # Pre-compile the regex for performance
        pattern_str = r"[-_ ]?".join(map(re.escape, search_keyword.lower().split()))
        self.url_regex = re.compile(pattern_str)

    # def parse(self, response):
    #     print(f"Successfully captured site from {response.url}")
    #
    #     for link in response.xpath("//a/@href").getall():
    #         # print(link)
    #         url = response.urljoin(link).lower()
    #
    #         # Use the regex to see if the URL slug contains the variation
    #         if self.url_regex.search(url):
    #             # Filter out search pages to ensure we only get product pages
    #             if "search" not in url and "query" not in url:
    #                 yield response.follow(url,
    #                                       callback=self.parse_product_page,
    #                                       meta={'download_timeout': 8}, #timeout after 8 seconds
    #                                       errback=self.handle_timeout)

    def start_requests(self):
        # 10 second timeout for the initial search/listing sites
        search_urls = self.start_urls
        for url in search_urls:
            yield scrapy.Request(
                url=url,
                callback=self.parse_search_results,
                meta={'download_timeout': 10}  # 10s Timer
            )

    def parse_search_results(self, response):
        # Link discovery logic (using your keyword strategy)
        # product_links = response.xpath("//a[contains(@href, 'product')]/@href").getall()

        for link in response.xpath("//a/@href").getall():
            # print(link)
            url = response.urljoin(link).lower()


            # Use the regex to see if the URL slug contains the variation
            if self.url_regex.search(url):
                # Filter out search pages to ensure we only get product pages
                if "search" not in url and "query" not in url:
                    print(f"url: {url}")
                    yield response.follow(
                        link,
                        callback=self.parse_product_page,
                        meta={'download_timeout': 15},  # 5s Timer
                        errback=self.handle_timeout )

        # for link in list(set(product_links)):
        #     # 5 second timeout for the individual product pages
        #     yield response.follow(
        #         link,
        #         callback=self.parse_product_page,
        #         meta={'download_timeout': 8},  # 5s Timer
        #         errback=self.handle_timeout )

    def parse_product_page(self, response):
        scripts = response.xpath('//script[@type="application/ld+json"]/text()').getall()


        for script_text in scripts:


            data = json.loads(script_text)

            # If the JSON is a dict with @graph, look inside. If not, treat as list or single dict.
            items = data.get('@graph', [data]) if isinstance(data, dict) else data
            if not isinstance(items, list): items = [items]

            for item in items:
                if item.get('@type') == 'Product':
                    # Safely drill down to price
                    offers = item.get('offers', [{}])
                    offer = offers[0] if isinstance(offers, list) else offers

                    specs = offer.get('priceSpecification', [{}])
                    spec = specs[0] if isinstance(specs, list) else specs

                    # Yield the final data
                    yield {
                        'name': html.unescape(item.get('name', '')),
                        'price': spec.get('price') or offer.get('price'),
                        'image': item.get('image'),
                        'url': response.url
                    }

    def handle_timeout(self, failure):
        # This function runs if the timer elapses (or other errors occur)
        # Scrapy automatically moves to the next request in the queue
        self.logger.error(f"Timer elapsed or Request failed: {failure.request.url}")




def main():
    df = pd.read_csv('laptopSites.csv')

    # Display the first 5 rows of the DataFrame

    urls = df[['URL', 'parameters', 'search_param']]
    # web_url = urls.iloc[13]['URL']
    # web_params = urls.iloc[13]['parameters']
    # search_param = urls.iloc[13]['search_param']
    #
    # full_url = web_url + web_params
    # final_url = update_url_parameter(full_url, search_param, 'hp omen')
    # print(final_url)

    num_rows = len(urls)
    search_urls = []
    for index, row in urls.iterrows():
        web_url = urls.iloc[index]['URL']
        web_params = urls.iloc[index]['parameters']
        search_param = urls.iloc[index]['search_param']

        full_url = web_url + web_params
        final_url = update_url_parameter(full_url, search_param, 'hp omen')
        search_urls.append(final_url)
        index += 1

    print(f"number of rows {num_rows}")
    print(search_urls)

    process = CrawlerProcess(settings={
        "FEEDS": {
            "scraped_products.json": {"format": "json"}, # Saves results here
        },
        "RETRY_ENABLED": False,           # Don't try again if the 5s/10s timer hits
        "DOWNLOAD_TIMEOUT": 15,           # Global fallback timeout
        "LOG_LEVEL": "ERROR",
    })

    spider = RawHtmlSpider
    process.crawl(spider,  search_urls=search_urls, filename="output.html", search_keyword="HP Omen")
    process.start()




if __name__ == "__main__":
    main()