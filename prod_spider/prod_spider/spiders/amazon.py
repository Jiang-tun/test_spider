import asyncio

import scrapy
from DrissionPage import ChromiumOptions, ChromiumPage
from scrapy.http import HtmlResponse

from prod_spider.items import ProdSpiderItem


class AmazonSpider(scrapy.Spider):
    name = "amazon"
    allowed_domains = ["www.amazon.com"]
    start_urls = ["https://www.amazon.com/s?k=iphone"]

    async def start(self):

        options = ChromiumOptions()
        options.auto_port()
        options.headless()
        options.set_browser_path('/usr/bin/chromium')
        options.set_argument('--no-sandbox')
        options.set_argument('--disable-dev-shm-usage')

        page = await asyncio.to_thread(ChromiumPage, options)
        try:
            target_url = self.start_urls[0]
            await asyncio.to_thread(page.get, target_url, timeout=12)
            html = page.html
            url = page.url or target_url
        finally:
            await asyncio.to_thread(page.quit)
            self.logger.debug("Browser 已关闭")

        response = HtmlResponse(url=url, body=html, encoding="utf-8")
        self.logger.debug("<<< %s", response)
        for item in self.parse(response):
            yield item

    def parse(self, response):
        # 定位每个商品卡片
        cards = response.xpath("//div[@data-component-type='s-search-result']")
        for card in cards:
            item = ProdSpiderItem()

            item["title"] = card.xpath(".//h2//span/text()").get()

            price_text = card.xpath(".//span[contains(@class,'a-price')]//span[@class='a-offscreen']/text()").get()
            item["price"] = price_text

            href = card.xpath(".//a[contains(@class,'s-link-style')]/@href").get()

            item["source_url"] = f"https://www.amazon.com{href}" if href else None

            yield item
