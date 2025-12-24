from playwright.async_api import async_playwright
from app.scrapers.base import BaseScraper
from app.models import Product
from app.utils import clean_price
import urllib.parse

class AmazonScraper(BaseScraper):
    async def search(self, query: str) -> list[Product]:
        products = []
        encoded_query = urllib.parse.quote(query)
        url = f"https://www.amazon.com.br/s?k={encoded_query}"

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            # Amazon precisa de um User-Agent real para não bloquear
            context = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            page = await context.new_page()

            try:
                await page.goto(url, timeout=15000)
                await page.wait_for_selector('div[data-component-type="s-search-result"]', timeout=5000)
                
                items = await page.query_selector_all('div[data-component-type="s-search-result"]')

                for item in items[:5]:
                    try:
                        # Seletores da Amazon BR
                        title_el = await item.query_selector('h2 span')
                        price_whole = await item.query_selector('.a-price-whole')
                        price_fraction = await item.query_selector('.a-price-fraction')
                        link_el = await item.query_selector('h2 a')
                        img_el = await item.query_selector('img.s-image')

                        if title_el and price_whole:
                            name = await title_el.inner_text()
                            
                            # Amazon separa reais de centavos
                            p_whole = await price_whole.inner_text()
                            p_frac = await price_fraction.inner_text() if price_fraction else "00"
                            price_text = f"{p_whole},{p_frac}" # Reconstrói "1000,00"
                            
                            link = "https://www.amazon.com.br" + await link_el.get_attribute('href')
                            img = await img_el.get_attribute('src')
                            
                            price_float = clean_price(price_text)

                            if price_float > 0:
                                products.append(Product(
                                    name=name,
                                    price=price_float,
                                    formatted_price=f"R$ {price_float:,.2f}",
                                    store="Amazon",
                                    link=link,
                                    image_url=img
                                ))
                    except Exception:
                        continue
            except Exception as e:
                print(f"Erro Amazon: {e}")
            finally:
                await browser.close()
        return products