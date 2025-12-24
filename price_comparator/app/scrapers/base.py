# app/scrapers/base.py
from abc import ABC, abstractmethod
from typing import List
from app.models import Product

class BaseScraper(ABC):
    @abstractmethod
    async def search(self, query: str) -> List[Product]:
        pass