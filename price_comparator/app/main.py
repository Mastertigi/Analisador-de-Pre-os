# app/main.py
import sys
import asyncio

# Configuração para Windows + Playwright
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from app.scrapers.kabum import KabumScraper
from app.scrapers.pichau import PichauScraper
from app.scrapers.amazon import AmazonScraper
import json

app = FastAPI()
templates = Jinja2Templates(directory="app/templates")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/search", response_class=HTMLResponse)
async def search_products(request: Request, query: str = Form(...)):
    scrapers = [
        KabumScraper(),
        PichauScraper(),
        AmazonScraper()
    ] 
    
    print(f"Buscando por: {query}...")
    tasks = [scraper.search(query) for scraper in scrapers]
    results_list = await asyncio.gather(*tasks)
    
    all_products = [item for sublist in results_list for item in sublist]
    
    # --- LÓGICA DE ANALYTICS ---
    stats = {
        "total_items": 0,
        "lowest_price": 0.0,
        "average_price": 0.0,
        "store_distribution": {},
        "price_by_store": {} # Menor preço encontrado em cada loja
    }

    if all_products:
        # 1. Ordenação
        all_products.sort(key=lambda x: x.price)
        
        # 2. Marca a melhor oferta
        lowest_price = all_products[0].price
        for p in all_products:
            p.is_best_price = (p.price == lowest_price)

        # 3. Estatísticas Gerais
        total_price = sum(p.price for p in all_products)
        stats["total_items"] = len(all_products)
        stats["lowest_price"] = f"{lowest_price:,.2f}"
        stats["average_price"] = f"{(total_price / len(all_products)):,.2f}"

        # 4. Dados para os Gráficos
        store_counts = {}
        min_prices = {}

        for p in all_products:
            # Contagem por loja
            store_counts[p.store] = store_counts.get(p.store, 0) + 1
            
            # Menor preço por loja
            if p.store not in min_prices:
                min_prices[p.store] = p.price
            else:
                if p.price < min_prices[p.store]:
                    min_prices[p.store] = p.price
        
        stats["store_distribution"] = store_counts
        stats["price_by_store"] = min_prices

    return templates.TemplateResponse("partials/results.html", {
        "request": request, 
        "products": all_products,
        "stats": stats, # Passamos as estatísticas para o HTML
        "query_term": query
    })