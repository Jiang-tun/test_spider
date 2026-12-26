import requests
from itemadapter import ItemAdapter
from urllib.parse import urlsplit, urlunsplit

def clean_url(url):
    if not url:
        return None
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))

class ProdSpiderPipeline:
    def open_spider(self, spider):
        self.buffer = []
        self.session = requests.Session()
        self.api_base = spider.crawler.settings.get("API_BASE", "http://127.0.0.1:8000/api/v1")

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        title = (adapter.get("title") or "").strip()
        if not title:
            return item

        price_raw = adapter.get("price")
        price = None
        if price_raw:
            cleaned = price_raw.replace("$", "").replace(",", "").strip()
            try:
                price = float(cleaned)
            except ValueError:
                price = None

        payload = {
            "title": title,
            "price": price,
            "source_url": clean_url(adapter.get("source_url")),
        }
        spider.logger.info("payload source_url: %s", payload["source_url"])
        self.buffer.append(payload)

        if len(self.buffer) >= 50:
            self._flush(spider)
        return item

    def _flush(self, spider):
        if not self.buffer:
            return
        try:
            resp = self.session.post(
                f"{self.api_base}/products/batch",
                json=self.buffer,
                timeout=30,
            )
            resp.raise_for_status()
        except requests.RequestException as e:
            spider.logger.error("批量写入失败: %s, count=%s", e, len(self.buffer))
        finally:
            self.buffer.clear()

    def close_spider(self, spider):
        self._flush(spider)