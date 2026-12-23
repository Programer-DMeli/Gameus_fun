"""Registro y verificación de cuentas a través de los puertos de persistencia y hash."""
from app.application.ports.accounts import AccountRepository, PasswordHasher
from app.domain.accounts.account import Account
from app.domain.accounts.errors import InvalidAccount, InvalidCredentials, WeakPassword


MIN_PASSWORD_LENGTH = 15


class Accounts:
    def __init__(self, repository: AccountRepository, passwords: PasswordHasher):
        self.repository = repository
        self.passwords = passwords

    def register(self, email: str, username: str, password: str) -> Account:
        email, username = email.strip(), username.strip()
        if not email or not username or not password:
            raise InvalidAccount()
        if len(password) < MIN_PASSWORD_LENGTH:
            raise WeakPassword()
        return self.repository.create(email, username, self.passwords.hash(password))

    def _verify(self, account: Account | None, password: str) -> Account:
        if account is None or not account.is_active or not self.passwords.verify(password, account.password_hash):
            raise InvalidCredentials()
        if self.passwords.needs_upgrade(account.password_hash):
            self.repository.upgrade_password(account.id, account.password_hash, self.passwords.hash(password))
        return account

    def login(self, email: str, password: str) -> Account:
        return self._verify(self.repository.find_by_email(email), password)

    def confirm_password(self, user_id: int, password: str) -> Account:
        return self._verify(self.repository.find_by_id(user_id), password)
