"""Composición de los puertos para las solicitudes HTTP."""
from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.outbound.postgres.results import PostgresResults
from app.adapters.outbound.postgres.accounts import PostgresAccounts
from app.adapters.outbound.postgres.passkeys import PostgresPasskeys
from app.adapters.outbound.postgres.progress import PostgresProgress
from app.adapters.outbound.postgres.riddles import PostgresAttempts, PostgresRiddles
from app.adapters.outbound.postgres.vocabulary import PostgresSavedWords, PostgresVocabulary
from app.adapters.outbound.redis.sessions import RedisSessions
from app.adapters.outbound.redis.client import redis_client
from app.adapters.outbound.redis.passkey_challenges import RedisPasskeyChallenges
from app.adapters.outbound.security.passwords import Pbkdf2Passwords
from app.adapters.outbound.security.webauthn import WebAuthnRegistration
from app.application.use_cases.accounts import Accounts
from app.application.use_cases.passkeys import Passkeys
from app.application.use_cases.memory import MemoryGames
from app.application.use_cases.progress import Progress
from app.application.use_cases.riddles import RiddleGames
from app.application.use_cases.scores import MemoryScores
from app.application.use_cases.vocabulary import Vocabulary, VocabularyGames
from app.db import get_db
from app.configs.settings import WEBAUTHN_ORIGIN, WEBAUTHN_RP_ID


def get_accounts(db: Session = Depends(get_db)) -> Accounts:
    return Accounts(PostgresAccounts(db), Pbkdf2Passwords())


def get_memory_games() -> MemoryGames:
    return MemoryGames(RedisSessions(redis_client))


def get_memory_scores(
    games: MemoryGames = Depends(get_memory_games),
    db: Session = Depends(get_db),
) -> MemoryScores:
    return MemoryScores(games, PostgresResults(db))


def get_riddle_games(db: Session = Depends(get_db)) -> RiddleGames:
    return RiddleGames(PostgresRiddles(db), PostgresAttempts(db))


def get_vocabulary(db: Session = Depends(get_db)) -> Vocabulary:
    return Vocabulary(PostgresVocabulary(db), PostgresSavedWords(db))


def get_vocabulary_games(
    vocabulary: Vocabulary = Depends(get_vocabulary),
    games: MemoryGames = Depends(get_memory_games),
) -> VocabularyGames:
    return VocabularyGames(vocabulary, games)


def get_progress(db: Session = Depends(get_db)) -> Progress:
    return Progress(PostgresProgress(db), PostgresSavedWords(db))


def get_passkeys(accounts: Accounts = Depends(get_accounts), db: Session = Depends(get_db)) -> Passkeys:
    return Passkeys(accounts, PostgresPasskeys(db), RedisPasskeyChallenges(redis_client),
                    WebAuthnRegistration(WEBAUTHN_RP_ID, WEBAUTHN_ORIGIN))
