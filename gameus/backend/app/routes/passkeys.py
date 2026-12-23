from uuid import UUID

from fastapi import APIRouter, Depends

from app.adapters.inbound.http.dependencies import get_passkeys
from app.adapters.inbound.http.auth_limits import limit_confirmation
from app.adapters.inbound.http.passkey_schemas import (
    ConfirmPassword, PasskeyResponse, RegisterPasskey, RegistrationOptionsResponse, VerifyPasskey,
)
from app.application.use_cases.passkeys import Passkeys
from app.auth import decode_token, get_required_user, get_token_from_request
from app.models.user import User


router = APIRouter(prefix="/api/auth/passkeys", tags=["passkeys"])


@router.get("", response_model=list[PasskeyResponse])
def list_passkeys(user: User = Depends(get_required_user), passkeys: Passkeys = Depends(get_passkeys)):
    return [PasskeyResponse.from_passkey(key) for key in passkeys.list(user.id)]


@router.post("/options", response_model=RegistrationOptionsResponse)
def registration_options(request: RegisterPasskey, user: User = Depends(get_required_user),
                         token: str = Depends(get_token_from_request), passkeys: Passkeys = Depends(get_passkeys)):
    limit_confirmation(user.id)
    registration_id, options = passkeys.begin(user.id, decode_token(token).jti, request.name, request.password)
    return RegistrationOptionsResponse(registration_id=registration_id, public_key=options)


@router.post("/verify", response_model=PasskeyResponse)
def register_passkey(request: VerifyPasskey, user: User = Depends(get_required_user),
                     token: str = Depends(get_token_from_request), passkeys: Passkeys = Depends(get_passkeys)):
    passkey = passkeys.finish(user.id, decode_token(token).jti, str(request.registration_id),
                              request.credential.model_dump(exclude_none=True))
    return PasskeyResponse.from_passkey(passkey)


@router.post("/{id}/revoke", response_model=PasskeyResponse)
def revoke_passkey(id: UUID, request: ConfirmPassword, user: User = Depends(get_required_user),
                   passkeys: Passkeys = Depends(get_passkeys)):
    limit_confirmation(user.id)
    return PasskeyResponse.from_passkey(passkeys.revoke(user.id, str(id), request.password))
