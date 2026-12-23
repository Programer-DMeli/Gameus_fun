from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.accounts.account import Account
from app.domain.accounts.errors import AccountAlreadyExists
from app.models.user import User


class PostgresAccounts:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def to_account(user: User) -> Account:
        return Account(user.id, user.username, user.email, user.hashed_password, bool(user.is_active))

    def find_by_email(self, email: str) -> Account | None:
        row = self.db.query(User).filter_by(email=email).one_or_none()
        return self.to_account(row) if row is not None else None

    def find_by_id(self, user_id: int) -> Account | None:
        row = self.db.get(User, user_id)
        return self.to_account(row) if row is not None else None

    def create(self, email: str, username: str, password_hash: str) -> Account:
        user = User(email=email, username=username, hashed_password=password_hash)
        self.db.add(user)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise AccountAlreadyExists()
        return self.to_account(user)

    def upgrade_password(self, user_id: int, previous_hash: str, new_hash: str):
        self.db.query(User).filter_by(id=user_id, hashed_password=previous_hash).update(
            {"hashed_password": new_hash}, synchronize_session=False,
        )
        self.db.commit()
