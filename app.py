import streamlit as st
import pandas as pd
from duckduckgo_search import DDGS
from googlesearch import search
import re
import time
import random

st.set_page_config(page_title="Comparador Universal Blindado", layout="wide")

# --- Função Auxiliar: Extrair Preço ---
def extrair_preco(texto):
    if not texto: return 0.0
    # Procura padrões: R$ 1.200,00 | 1.200,99 | R$1200
    # O regex ignora pontos de milhar e foca na estrutura
    padrao = r"R\$\s?(\d{1,3}(?:\.?\d{3})*,\d{2})"
    match = re.search(padrao, texto)
    if match:
        valor_limpo = match.group(1).replace('.', '').replace(',', '.')
        try:
            return float(valor_limpo)
        except:
            return 0.0
    return 0.0

# --- Função Auxiliar: Identificar Loja ---
def identificar_loja(link):
    lojas_conhecidas = {
        "mercadolivre": "Mercado Livre", "amazon": "Amazon", "kabum": "Kabum",
        "magazineluiza": "Magalu", "pichau": "Pichau", "terabyteshop": "Terabyte",
        "girafa": "Girafa", "fastshop": "Fast Shop", "casasbahia": "Casas Bahia"
    }
    for key, nome in lojas_conhecidas.items():
        if key in link: return nome
    
    # Se não for conhecida, pega o domínio
    try:
        domain = link.split('//')[1].split('/')[0].replace('www.', '')
        return domain.capitalize()
    except:
        return "Site Diverso"

# --- Backend de Busca Robusto ---
@st.cache_data(ttl=600)
def buscar_multiplas_fontes(termo):
    resultados = []
    
    # --- ESTRATÉGIA 1: DuckDuckGo (Modo HTML - Mais seguro contra bloqueio) ---
    try:
        # print("Tentando DuckDuckGo HTML...")
        with DDGS() as ddgs:
            # Backend 'html' é mais lento mas falha menos
            ddg_gen = ddgs.text(
                f"{termo} comprar preço brasil", 
                region='br-pt', 
                backend='html', 
                max_results=15
            )
            
            for r in ddg_gen:
                resultados.append({
                    'titulo': r.get('title', ''),
                    'link': r.get('href', ''),
                    'resumo': r.get('body', ''),
                    'fonte': 'DuckDuckGo'
                })
    except Exception as e:
        print(f"Erro no DuckDuckGo: {e}")

    # --- ESTRATÉGIA 2: Google Search (Fallback) ---
    # Se o DDG retornar pouco ou nada, aciona o Google
    if len(resultados) < 5:
        try:
            # print("Tentando Google Search...")
            # Busca links no google
            google_links = search(f"{termo} preço comprar", num_results=10, lang="pt")
            for link in google_links:
                # O Google Search simples não traz titulo/resumo, apenas o link
                # Vamos tentar deduzir o titulo do próprio link para não ficar vazio
                titulo_provisorio = link.split('/')[-1].replace('-', ' ').replace('.html', '')
                if titulo_provisorio.strip() == "": 
                    titulo_provisorio = termo
                
                resultados.append({
                    'titulo': titulo_provisorio.title(),
                    'link': link,
                    'resumo': "Resultado do Google Search (Preço deve ser verificado no site)",
                    'fonte': 'Google'
                })
        except Exception as e:
            print(f"Erro no Google: {e}")

    # --- Processamento dos Dados ---
    dados_finais = []
    links_vistos = set() # Para evitar duplicatas

    for item in resultados:
        link = item['link']
        if link in links_vistos: continue
        links_vistos.add(link)

        # Filtra sites irrelevantes (Youtube, PDF, etc)
        if any(x in link for x in ['youtube', 'pdf', 'facebook', 'instagram']): continue

        preco = extrair_preco(item['titulo'])
        if preco == 0:
            preco = extrair_preco(item['resumo'])

        dados_finais.append({
            'Produto': item['titulo'],
            'Preço Estimado (R$)': preco,
            'Loja': identificar_loja(link),
            'Link': link,
            'Fonte Busca': item['fonte']
        })

    return pd.DataFrame(dados_finais)

# --- Frontend Streamlit ---
st.title("🕵️ Comparador Blindado")
st.markdown("Usa **DuckDuckGo (modo HTML)** e **Google** simultaneamente para garantir resultados.")

termo = st.text_input("O que você quer comprar?", "RTX 4060")

if st.button("Buscar Ofertas"):
    with st.spinner("Consultando múltiplos motores de busca..."):
        df = buscar_multiplas_fontes(termo)
        
        if not df.empty:
            # Separa quem tem preço de quem não tem
            df_com_preco = df[df['Preço Estimado (R$)'] > 0].sort_values("Preço Estimado (R$)")
            df_sem_preco = df[df['Preço Estimado (R$)'] == 0]

            st.success(f"Encontrados {len(df)} links relevantes.")
            
            if not df_com_preco.empty:
                st.subheader("💲 Preços Identificados")
                st.dataframe(
                    df_com_preco,
                    column_config={
                        "Link": st.column_config.LinkColumn("Acessar Loja"),
                        "Preço Estimado (R$)": st.column_config.NumberColumn(format="R$ %.2f")
                    },
                    hide_index=True,
                    use_container_width=True
                )
            
            if not df_sem_preco.empty:
                st.subheader("🔗 Outras Lojas (Preço não visível no resumo)")
                st.dataframe(
                    df_sem_preco[['Produto', 'Loja', 'Link']],
                    column_config={"Link": st.column_config.LinkColumn("Acessar Loja")},
                    hide_index=True,
                    use_container_width=True
                )
        else:
            st.error("Nenhum resultado encontrado. Sua conexão pode estar bloqueando os buscadores.")