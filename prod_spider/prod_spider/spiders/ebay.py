import asyncio

import scrapy
from DrissionPage import ChromiumOptions, ChromiumPage
from scrapy.http import HtmlResponse

from prod_spider.items import ProdSpiderItem


class EbaySpider(scrapy.Spider):
    name = "ebay"
    headless = False
    allowed_domains = ["cn.ebay.com", "www.ebay.com", "ebay.com"]
    start_urls = ["https://cn.ebay.com/b/Camera-Lenses/3323/bn_1884683"]

    async def start(self):
        co = ChromiumOptions()
        co.set_browser_path('/usr/bin/chromium')
        co.set_local_port(9222)
        co.set_user_data_path('/tmp/chrome-profile-amazon')  # 关键：独立目录，避免冲突
        co.headless(True)
        co.set_argument('--headless=new')  # 显式加，比 headless() 更明确
        co.set_argument('--no-sandbox')
        co.set_argument('--disable-dev-shm-usage')
        co.set_argument('--disable-gpu')

        page = await asyncio.to_thread(ChromiumPage, co)

        try:
            target_url = self.start_urls[0]
            loaded = await asyncio.to_thread(page.get, target_url, timeout=15)
            if not loaded:
                self.logger.warning("eBay page did not finish loading within 15 seconds")

            html = page.html
            url = page.url or target_url
            response = HtmlResponse(url=url, body=html, encoding="utf-8")
            self.logger.info(f":::{response.text}")
            for attempt in range(1, 4):
                page_title = (response.xpath("//title/text()").get() or "").strip()
                if page_title != "Error Page | eBay" and self._find_cards(response):
                    break
                if attempt == 3:
                    break
                self.logger.warning(
                    "尝试刷新 (attempt %s/3)",
                    attempt + 1,
                )
                await asyncio.to_thread(page.refresh, True)
                await asyncio.to_thread(page.wait.doc_loaded, timeout=15)
                await asyncio.to_thread(page.wait, 2)
                html = page.html
                url = page.url or target_url
                response = HtmlResponse(url=url, body=html, encoding="utf-8")
        finally:
            await asyncio.to_thread(page.quit)
            self.logger.info("browser close")

        for item in self.parse(response):
            yield item

    @staticmethod
    def _find_cards(response):
        card_selectors = (
            "//li[contains(concat(' ', normalize-space(@class), ' '), ' s-card ')]",
            "//li[contains(concat(' ', normalize-space(@class), ' '), ' s-item ')]",
            "//div[contains(concat(' ', normalize-space(@class), ' '), ' su-card-container ')]",
            "//div[contains(concat(' ', normalize-space(@class), ' '), ' su-grid__item ')]",
        )
        for selector in card_selectors:
            cards = response.xpath(selector)
            if cards:
                return cards
        return []

    def parse(self, response):
        page_title = (response.xpath("//title/text()").get() or "").strip()
        if page_title == "Error Page | eBay" or "Pardon Our Interruption" in response.text:
            self.logger.warning("eBay returned an error or verification page instead of search results")
            return

        cards = self._find_cards(response)
        if not cards:
            self.logger.warning("No eBay product cards found; the page structure may have changed")
            return

        for card in cards:
            item = ProdSpiderItem()

            title = (
                card.xpath(".//h3//text()").get()
                or card.xpath(".//*[contains(@class, 's-card__title')]//text()").get()
                or card.xpath(".//*[contains(@class, 's-item__title')]//text()").get()
            )
            price = (
                card.xpath(".//*[contains(@class, 's-card__price')]//text()").get()
                or card.xpath(".//*[contains(@class, 's-item__price')]//text()").get()
                or card.xpath(".//*[contains(@class, 'su-item-card__price')]//text()").get()
            )
            href = card.xpath(".//a[contains(@href, '/itm/')]/@href").get() or card.xpath(".//a/@href").get()

            if not title:
                continue

            item["title"] = title.strip()
            item["price"] = price.strip() if price else None
            item["source_url"] = response.urljoin(href) if href else None

            yield item
