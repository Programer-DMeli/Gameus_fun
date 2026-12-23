import unittest
from dataclasses import replace

from app.application.use_cases.accounts import Accounts
from app.application.use_cases.passkeys import Passkeys
from app.domain.accounts.account import Account
from app.domain.accounts.errors import (
    AccountAlreadyExists, InvalidCredentials, PasskeyChallengeInvalid, PasskeyNotFound, PasskeyVerificationFailed, WeakPassword,
)
from app.domain.accounts.passkey import VerifiedCredential


class AccountRepository:
    def __init__(self):
        self.accounts = {1: Account(1, "previous", "old@example.invalid", "old", True)}

    def find_by_email(self, email):
        return next((account for account in self.accounts.values() if account.email == email), None)

    def find_by_id(self, user_id):
        return self.accounts.get(user_id)

    def create(self, email, username, password_hash):
        if self.find_by_email(email):
            raise AccountAlreadyExists()
        account = Account(len(self.accounts) + 1, username, email, password_hash, True)
        self.accounts[account.id] = account
        return account

    def upgrade_password(self, user_id, previous_hash, new_hash):
        if self.accounts[user_id].password_hash == previous_hash:
            self.accounts[user_id] = replace(self.accounts[user_id], password_hash=new_hash)


class Passwords:
    def hash(self, password): return "hash:" + password
    def verify(self, password, stored): return stored in (password, self.hash(password))
    def needs_upgrade(self, stored): return not stored.startswith("hash:")


class Credentials:
    def __init__(self):
        self.keys = {}

    def list(self, user_id):
        return [key for key in self.keys.values() if key.user_id == user_id]

    def save(self, key):
        self.keys[key.id] = key
        return key

    def revoke(self, user_id, id, now):
        key = self.keys.get(id)
        if key is None or key.user_id != user_id:
            raise PasskeyNotFound()
        if key.revoked_at is None:
            self.keys[id] = replace(key, revoked_at=now)
        return self.keys[id]


class Challenges:
    def __init__(self):
        self.values = {}

    def create(self, user_id, session_id, registration_id, challenge):
        self.values[user_id, session_id, registration_id] = challenge

    def consume(self, user_id, session_id, registration_id):
        return self.values.pop((user_id, session_id, registration_id), None)


class Verifier:
    def options(self, account, challenge, excluded):
        return {"challenge": challenge, "excluded": excluded}

    def verify(self, credential, challenge):
        if credential.get("challenge") != challenge:
            raise PasskeyVerificationFailed()
        return VerifiedCredential(b"test-id", b"test-public-key", 0)


class AccountsTest(unittest.TestCase):
    def setUp(self):
        self.repository = AccountRepository()
        self.accounts = Accounts(self.repository, Passwords())

    def test_password_upgrade_and_identity(self):
        self.assertEqual(self.accounts.login("old@example.invalid", "old").id, 1)
        self.assertEqual(self.repository.find_by_id(1).password_hash, "hash:old")
        with self.assertRaises(WeakPassword):
            self.accounts.register("weak@example.invalid", "weak", "short")
        account = self.accounts.register("new@example.invalid", "new", "secret-for-test")
        self.assertEqual(self.accounts.login(account.email, "secret-for-test"), account)
        with self.assertRaises(InvalidCredentials):
            self.accounts.login(account.email, "incorrect")
        with self.assertRaises(AccountAlreadyExists):
            self.accounts.register(account.email, "other", "secret-for-test")

    def test_passkey_management_bound_to_account_and_session(self):
        other = self.accounts.register("other@example.invalid", "other", "passphrase-for-test")
        passkeys = Passkeys(self.accounts, Credentials(), Challenges(), Verifier())
        with self.assertRaises(InvalidCredentials):
            passkeys.begin(1, "session", "Device", "incorrect")
        registration_id, options = passkeys.begin(1, "session", "Device", "old")
        with self.assertRaises(PasskeyChallengeInvalid):
            passkeys.finish(other.id, "session", registration_id, options)
        with self.assertRaises(PasskeyChallengeInvalid):
            passkeys.finish(1, "another", registration_id, options)
        key = passkeys.finish(1, "session", registration_id, options)
        self.assertEqual(passkeys.list(1), [key])
        self.assertEqual(passkeys.list(other.id), [])
        with self.assertRaises(PasskeyChallengeInvalid):
            passkeys.finish(1, "session", registration_id, options)
        with self.assertRaises(PasskeyNotFound):
            passkeys.revoke(other.id, key.id, "passphrase-for-test")
        with self.assertRaises(InvalidCredentials):
            passkeys.revoke(1, key.id, "incorrect")
        revoked = passkeys.revoke(1, key.id, "old")
        self.assertIsNotNone(revoked.revoked_at)
        self.assertEqual(passkeys.revoke(1, key.id, "old"), revoked)

        registration_id, _ = passkeys.begin(1, "session", "Invalid", "old")
        with self.assertRaises(PasskeyVerificationFailed):
            passkeys.finish(1, "session", registration_id, {})
        with self.assertRaises(PasskeyChallengeInvalid):
            passkeys.finish(1, "session", registration_id, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
