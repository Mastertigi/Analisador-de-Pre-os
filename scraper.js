const puppeteer = require('puppeteer');

async function scrapeGoogleShopping(productName) {
    console.log(`🔍 Iniciando busca por: ${productName}...`);
    
    // Inicia o navegador
    // 'headless: "new"' roda sem interface gráfica (mais rápido)
    // Para ver o navegador abrindo, mude para 'headless: false'
    const browser = await puppeteer.launch({ 
        headless: "new",
        args: ['--no-sandbox', '--disable-setuid-sandbox'] 
    });
    
    const page = await browser.newPage();

    // Define um User-Agent real para não ser detectado como bot imediatamente
    await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36');

    try {
        // Vai para o Google Shopping
        // O parâmetro 'tbm=shop' força a aba Shopping e 'q=' é a busca
        const url = `https://www.google.com/search?q=${encodeURIComponent(productName)}&tbm=shop`;
        await page.goto(url, { waitUntil: 'networkidle2' });

        // Espera os seletores de resultado carregarem
        await page.waitForSelector('.sh-dgr__content');

        // Extrai os dados da página
        const products = await page.evaluate(() => {
            const results = [];
            // Seletores do Google Shopping (podem mudar, são classes ofuscadas)
            // .sh-dgr__content costuma ser o container do card do produto
            const items = document.querySelectorAll('.sh-dgr__content');

            items.forEach((item, index) => {
                if (index > 4) return; // Pega apenas os top 5 para o exemplo

                const titleEl = item.querySelector('h3');
                const priceEl = item.querySelector('.a8Pemb'); // Classe comum para preço
                const shopEl = item.querySelector('.aULzUe');  // Classe comum para nome da loja
                const linkEl = item.querySelector('a');

                if (titleEl && priceEl) {
                    results.push({
                        titulo: titleEl.innerText,
                        preco: priceEl.innerText,
                        loja: shopEl ? shopEl.innerText : 'Google Shopping Vários',
                        link: linkEl ? linkEl.href : ''
                    });
                }
            });
            return results;
        });

        return products;

    } catch (error) {
        console.error("Erro durante o scraping:", error);
        return [];
    } finally {
        await browser.close();
    }
}

// --- Execução ---
(async () => {
    const termo = 'PlayStation 5 Slim';
    const dados = await scrapeGoogleShopping(termo);
    
    console.log("--- RESULTADO JSON UNIFICADO ---");
    console.log(JSON.stringify(dados, null, 2));
})();