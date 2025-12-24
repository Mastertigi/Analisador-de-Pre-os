from playwright.async_api import async_playwright
from app.scrapers.base import BaseScraper
from app.models import Product
from app.utils import clean_price
import urllib.parse

class KabumScraper(BaseScraper):
    async def search(self, query: str) -> list[Product]:
        products = []
        encoded_query = urllib.parse.quote(query)
        url = f"https://www.kabum.com.br/busca/{encoded_query}"

        async with async_playwright() as p:
            # Launch com headless=True, mas vamos configurar um contexto mais "humano"
            browser = await p.chromium.launch(headless=True)
            
            # User-Agent é o "RG" do navegador. Usamos um de Chrome no Windows 10.
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()
            
            # Otimização: Bloqueia carregamento de imagens e fontes para ser MUITO mais rápido
            await page.route("**/*", lambda route: route.abort() 
                             if route.request.resource_type in ["image", "font"] 
                             else route.continue_())

            try:
                # wait_until="domcontentloaded" é o segredo. Não espera rodinhas pararem de girar.
                await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                
                # Espera o article aparecer
                await page.wait_for_selector('main article', timeout=10000)

                items = await page.query_selector_all('main article')

                for item in items[:5]:
                    try:
                        name_el = await item.query_selector('span.nameCard')
                        price_el = await item.query_selector('span.priceCard')
                        link_el = await item.query_selector('a')
                        
                        # Kabum as vezes carrega a imagem via Lazy Load, então o src pode não estar lá.
                        # Tentamos pegar, mas sem bloquear se falhar.
                        img_el = await item.query_selector('img')
                        img = await img_el.get_attribute('src') if img_el else None

                        if name_el and price_el and link_el:
                            name = await name_el.inner_text()
                            price_text = await price_el.inner_text()
                            link = "https://www.kabum.com.br" + await link_el.get_attribute('href')

                            price_float = clean_price(price_text)

                            products.append(Product(
                                name=name,
                                price=price_float,
                                formatted_price=f"R$ {price_float:,.2f}",
                                store="Kabum",
                                link=link,
                                image_url=img
                            ))
                    except Exception:
                        continue

            except Exception as e:
                print(f"Erro no scraper Kabum: {e}")
            finally:
                await browser.close()
        
        return products