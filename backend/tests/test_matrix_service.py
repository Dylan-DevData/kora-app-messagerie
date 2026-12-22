import hashlib
import hmac
import unittest
from unittest.mock import patch

from fastapi import HTTPException

from config import settings
from services.matrix_service import login_matrix, matrix_user_id, provision_matrix_account


class MatrixServiceTests(unittest.TestCase):
    def setUp(self):
        self.old_values = (settings.matrix_homeserver_url, settings.matrix_server_name, settings.matrix_registration_shared_secret)
        settings.matrix_homeserver_url = "http://localhost:8008"
        settings.matrix_server_name = "localhost"
        settings.matrix_registration_shared_secret = "local-test-secret"

    def tearDown(self):
        settings.matrix_homeserver_url, settings.matrix_server_name, settings.matrix_registration_shared_secret = self.old_values

    @patch("services.matrix_service.httpx.Client")
    def test_synapse_shared_secret_registration_uses_documented_mac(self, client_factory):
        client = client_factory.return_value.__enter__.return_value
        client.get.return_value.json.return_value = {"nonce": "one-time-nonce"}
        client.post.return_value.is_success = True
        client.post.return_value.json.return_value = {"user_id": "@koneya_aya:localhost"}

        result = provision_matrix_account("Aya", "Aya Mboa", "a-secure-password")

        self.assertEqual(result, "@koneya_aya:localhost")
        payload = client.post.call_args.kwargs["json"]
        expected = hmac.new(
            b"local-test-secret",
            b"one-time-nonce\x00koneya_aya\x00a-secure-password\x00notadmin",
            hashlib.sha1,
        ).hexdigest()
        self.assertEqual(payload["mac"], expected)
        self.assertFalse(payload["admin"])
        self.assertEqual(payload["displayname"], "Aya Mboa")

    @patch("services.matrix_service.httpx.Client")
    def test_matrix_login_returns_client_session_fields(self, client_factory):
        client = client_factory.return_value.__enter__.return_value
        client.post.return_value.json.return_value = {
            "user_id": "@koneya_aya:localhost",
            "device_id": "DEVICE1",
            "access_token": "matrix-access-token",
        }

        session = login_matrix("aya", "password")

        self.assertEqual(session["user_id"], "@koneya_aya:localhost")
        self.assertEqual(session["device_id"], "DEVICE1")
        self.assertEqual(session["access_token"], "matrix-access-token")
        self.assertEqual(matrix_user_id("aya"), "@koneya_aya:localhost")

    def test_matrix_not_configured_is_reported(self):
        settings.matrix_registration_shared_secret = None
        with self.assertRaises(HTTPException) as caught:
            login_matrix("aya", "password")
        self.assertEqual(caught.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
