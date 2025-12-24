# app/utils.py
import re

def clean_price(price_str: str) -> float:
    if not price_str:
        return 0.0
    # Remove R$, espaços e caracteres invisíveis
    clean = re.sub(r'[^\d,]', '', price_str)
    # Troca vírgula decimal por ponto
    clean = clean.replace(',', '.')
    try:
        return float(clean)
    except ValueError:
        return 0.0