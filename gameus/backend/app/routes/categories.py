"""Endpoints de categorías para la API de Gameus."""

from fastapi import APIRouter

router = APIRouter(prefix="/api/categories", tags=["categories"])

@router.get("")
async def list_categories():
    """Listar todas las categorías disponibles."""
    return ["animales", "paises", "ingles", "figuras", "frutas"]

@router.get("/{category}")
async def get_category_items(category: str):
    """Obtener la lista de palabras/imágenes de una categoría dada."""
    # Placeholder - en un proyecto real, esto vendría de la base de datos
    items = {
        "animales": ["🐱", "🐶", "🐺", "🐯"],
        "paises": ["🇪🇸", "🇺🇸", "🇲🇽", "🇯🇵"],
        "ingles": ["cat", "dog", "house", "car"],
        "figuras": ["🟢", "🔵", "🟡", "🔴"],
        "frutas": ["🍎", "🍌", "🍇", "🍉"],
    }
    category_key = category.lower()
    if category_key in items:
        return items[category_key]
    return []