"""Adaptador de la ceremonia de registro WebAuthn."""
from urllib.parse import urlparse

from webauthn import generate_registration_options, verify_registration_response
from webauthn.helpers import options_to_json_dict
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
    AttestationConveyancePreference, AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor, ResidentKeyRequirement, UserVerificationRequirement,
)

from app.domain.accounts.account import Account
from app.domain.accounts.errors import PasskeyVerificationFailed
from app.domain.accounts.passkey import VerifiedCredential


class WebAuthnRegistration:
    def __init__(self, rp_id: str, origin: str):
        parsed = urlparse(origin)
        host = parsed.hostname or ""
        if (parsed.scheme != "https" and not (parsed.scheme == "http" and host == "localhost")
                or parsed.path not in ("", "/") or parsed.query or parsed.fragment
                or parsed.username or parsed.password
                or not (host == rp_id or host.endswith("." + rp_id))):
            raise ValueError("Configuración WebAuthn inválida")
        self.rp_id = rp_id
        self.origin = origin

    def options(self, account: Account, challenge: bytes, excluded: list[bytes]) -> dict:
        options = generate_registration_options(
            rp_id=self.rp_id,
            rp_name="Gameus",
            user_id=account.id.to_bytes(8, "big"),
            user_name=account.email,
            user_display_name=account.username,
            challenge=challenge,
            timeout=300_000,
            attestation=AttestationConveyancePreference.NONE,
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.REQUIRED,
                user_verification=UserVerificationRequirement.REQUIRED,
            ),
            exclude_credentials=[PublicKeyCredentialDescriptor(id=credential_id) for credential_id in excluded],
        )
        return options_to_json_dict(options)

    def verify(self, credential: dict, challenge: bytes) -> VerifiedCredential:
        try:
            verified = verify_registration_response(
                credential=credential,
                expected_challenge=challenge,
                expected_origin=self.origin,
                expected_rp_id=self.rp_id,
                require_user_presence=True,
                require_user_verification=True,
            )
        except (WebAuthnException, ValueError, TypeError):
            raise PasskeyVerificationFailed()
        return VerifiedCredential(verified.credential_id, verified.credential_public_key, verified.sign_count)
