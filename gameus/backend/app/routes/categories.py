"""Endpoints de categorías de memoria."""
from fastapi import APIRouter

from app.domain.memory.catalog import CATEGORIES

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("", response_model=list[str])
def list_categories():
    return list(CATEGORIES)


@router.get("/{category}", response_model=list[str])
def get_category_items(category: str):
    return list(CATEGORIES.get(category.lower(), ()))
