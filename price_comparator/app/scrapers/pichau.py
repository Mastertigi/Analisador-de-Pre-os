from playwright.async_api import async_playwright
from app.scrapers.base import BaseScraper
from app.models import Product
from app.utils import clean_price
import urllib.parse

class PichauScraper(BaseScraper):
    async def search(self, query: str) -> list[Product]:
        products = []
        encoded_query = urllib.parse.quote(query)
        url = f"https://www.pichau.com.br/search?q={encoded_query}&sort=price-asc"

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            # Adicionando User-Agent para a Pichau não bloquear
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()
            
            try:
                # Timeout de 30s e espera apenas o DOM carregar
                await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                
                # Tenta esperar pelo container principal
                try:
                    await page.wait_for_selector('main', timeout=10000)
                except:
                    print("Pichau: Timeout esperando 'main'.")
                    return []

                # Seletor genérico para cards de produto na Pichau
                candidate_items = await page.query_selector_all('main >> a[href*="/"]')

                count = 0
                for item in candidate_items:
                    if count >= 5: break
                    
                    try:
                        text_content = await item.inner_text()
                        href = await item.get_attribute('href')
                        
                        if "R$" not in text_content or not href:
                            continue

                        # Lógica de extração de nome
                        name_el = await item.query_selector('h2')
                        name = await name_el.inner_text() if name_el else text_content.split('\n')[0]

                        # Lógica de extração de preço (Prioridade: à vista)
                        lines = text_content.split('\n')
                        price_text = ""
                        for line in lines:
                            if "R$" in line and "à vista" in line.lower():
                                price_text = line
                                break
                        if not price_text:
                            for line in lines: # Fallback
                                if "R$" in line:
                                    price_text = line
                                    break

                        # Imagem
                        img_el = await item.query_selector('img')
                        img = await img_el.get_attribute('src') if img_el else ""
                        
                        price_float = clean_price(price_text)
                        
                        if price_float > 50: 
                            products.append(Product(
                                name=name[:100],
                                price=price_float,
                                formatted_price=f"R$ {price_float:,.2f}",
                                store="Pichau",
                                link="https://www.pichau.com.br" + href if not href.startswith('http') else href,
                                image_url=img
                            ))
                            count += 1

                    except Exception:
                        continue

            except Exception as e:
                print(f"Erro no Scraper Pichau: {e}")
            finally:
                await browser.close()
        
        return products