import hashlib
import hmac
from typing import Any

import httpx
from fastapi import HTTPException

from config import settings


def matrix_localpart(username: str) -> str:
    return f"koneya_{username.lower()}"


def matrix_user_id(username: str) -> str:
    if not settings.matrix_server_name:
        raise HTTPException(503, "La messagerie E2EE n'est pas configurée.")
    return f"@{matrix_localpart(username)}:{settings.matrix_server_name}"


def _base_url() -> str:
    if not settings.matrix_enabled or not settings.matrix_homeserver_url:
        raise HTTPException(503, "La messagerie E2EE n'est pas configurée.")
    return settings.matrix_homeserver_url.rstrip("/")


def provision_matrix_account(username: str, display_name: str, password: str) -> str:
    """Create a non-admin Matrix account using Synapse's documented shared-secret API."""
    base_url = _base_url()
    assert settings.matrix_registration_shared_secret is not None
    localpart = matrix_localpart(username)
    try:
        with httpx.Client(timeout=8) as client:
            nonce_response = client.get(f"{base_url}/_synapse/admin/v1/register")
            nonce_response.raise_for_status()
            nonce = nonce_response.json()["nonce"]
            payload = b"\x00".join(
                (nonce.encode(), localpart.encode(), password.encode(), b"notadmin")
            )
            mac = hmac.new(
                settings.matrix_registration_shared_secret.encode(), payload, hashlib.sha1
            ).hexdigest()
            response = client.post(
                f"{base_url}/_synapse/admin/v1/register",
                json={"nonce": nonce, "username": localpart, "displayname": display_name, "password": password, "admin": False, "mac": mac},
            )
            if response.is_success:
                return response.json()["user_id"]
            # A previous successful registration is safe only if the user's password still matches.
            if response.status_code == 400 and response.json().get("errcode") == "M_USER_IN_USE":
                session = login_matrix(username, password)
                return session["user_id"]
            raise HTTPException(503, "Le serveur de messagerie n'a pas pu créer le compte.")
    except HTTPException:
        raise
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise HTTPException(503, "Le serveur de messagerie est indisponible ou mal configuré.") from exc


def login_matrix(username: str, password: str) -> dict[str, str]:
    base_url = _base_url()
    try:
        with httpx.Client(timeout=8) as client:
            response = client.post(
                f"{base_url}/_matrix/client/v3/login",
                json={
                    "type": "m.login.password",
                    "identifier": {"type": "m.id.user", "user": matrix_localpart(username)},
                    "password": password,
                    "initial_device_display_name": "KORA Web",
                },
            )
            response.raise_for_status()
            data: dict[str, Any] = response.json()
            return {
                "homeserver_url": base_url,
                "user_id": data["user_id"],
                "device_id": data["device_id"],
                "access_token": data["access_token"],
            }
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise HTTPException(503, "Impossible d'ouvrir une session de messagerie. Réessayez ou vérifiez le serveur Matrix.") from exc

