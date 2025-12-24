# app/models.py
from pydantic import BaseModel

class Product(BaseModel):
    name: str
    price: float
    formatted_price: str
    store: str
    link: str
    image_url: str | None = None
    is_best_price: bool = False