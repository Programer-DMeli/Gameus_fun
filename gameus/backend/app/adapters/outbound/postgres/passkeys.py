from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.accounts.errors import PasskeyConflict, PasskeyNotFound
from app.domain.accounts.passkey import Passkey
from app.models.passkey import PasskeyCredential


class PostgresPasskeys:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def to_domain(row: PasskeyCredential) -> Passkey:
        return Passkey(
            id=row.id, user_id=row.user_id, name=row.name, credential_id=row.credential_id,
            public_key=row.public_key, sign_count=row.sign_count, created_at=row.created_at, revoked_at=row.revoked_at,
        )

    def list(self, user_id: int) -> list[Passkey]:
        rows = (self.db.query(PasskeyCredential).filter_by(user_id=user_id)
                .order_by(PasskeyCredential.created_at.desc(), PasskeyCredential.id).all())
        return [self.to_domain(row) for row in rows]

    def save(self, passkey: Passkey) -> Passkey:
        row = PasskeyCredential(
            id=passkey.id, user_id=passkey.user_id, name=passkey.name, credential_id=passkey.credential_id,
            public_key=passkey.public_key, sign_count=passkey.sign_count, created_at=passkey.created_at,
        )
        self.db.add(row)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise PasskeyConflict()
        return self.to_domain(row)

    def revoke(self, user_id: int, id: str, now: datetime) -> Passkey:
        try:
            row = (self.db.query(PasskeyCredential).filter_by(user_id=user_id, id=id)
                   .with_for_update().one_or_none())
            if row is None:
                raise PasskeyNotFound()
            if row.revoked_at is None:
                row.revoked_at = now
            self.db.commit()
            return self.to_domain(row)
        except Exception:
            self.db.rollback()
            raise
