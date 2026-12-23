"""Adaptador HTTP del diccionario y las palabras guardadas."""
from fastapi import APIRouter, Depends, Response

from app.adapters.inbound.http.dependencies import get_vocabulary
from app.adapters.inbound.http.vocabulary_schemas import (
    CollectionDetailResponse, CollectionResponse, SaveWordRequest, WordResponse,
)
from app.application.use_cases.vocabulary import Vocabulary
from app.auth import get_optional_user
from app.models.user import User

router = APIRouter(prefix="/api/vocabulary", tags=["vocabulary"])


@router.get("/collections", response_model=list[CollectionResponse])
def list_collections(vocabulary: Vocabulary = Depends(get_vocabulary)):
    return [CollectionResponse.from_collection(collection) for collection in vocabulary.collections()]


@router.get("/collections/{collection_id}", response_model=CollectionDetailResponse)
def get_collection(collection_id: str, vocabulary: Vocabulary = Depends(get_vocabulary)):
    return CollectionDetailResponse.from_detail(vocabulary.collection(collection_id))


@router.get("/words/{word_id}", response_model=WordResponse)
def get_word(word_id: str, vocabulary: Vocabulary = Depends(get_vocabulary)):
    return WordResponse.from_word(vocabulary.word(word_id))


@router.get("/saved", response_model=list[WordResponse])
def list_saved(vocabulary: Vocabulary = Depends(get_vocabulary), user: User | None = Depends(get_optional_user)):
    return [WordResponse.from_word(word) for word in vocabulary.saved(user.id if user else None)]


@router.post("/saved", response_model=WordResponse)
def save_word(request: SaveWordRequest, vocabulary: Vocabulary = Depends(get_vocabulary),
              user: User | None = Depends(get_optional_user)):
    return WordResponse.from_word(vocabulary.save(request.word_id, user.id if user else None))


@router.delete("/saved/{word_id}", status_code=204, response_class=Response)
def remove_word(word_id: str, vocabulary: Vocabulary = Depends(get_vocabulary),
                user: User | None = Depends(get_optional_user)):
    vocabulary.remove(word_id, user.id if user else None)
    return Response(status_code=204)
