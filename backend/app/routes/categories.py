from fastapi import APIRouter

router = APIRouter(prefix="/categories", tags=["categories"])

@router.get("")
def list_categories():
    return ["animales", "paises", "ingles", "figuras", "frutas"]

@router.get("/{category}")
def get_category(category: str):
    return {"category": category, "items": []}