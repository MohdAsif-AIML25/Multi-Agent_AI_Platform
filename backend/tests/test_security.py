"""Unit tests for password hashing and JWT lifecycle."""

import pytest

from app.core import security


class TestPasswordHashing:
    def test_hash_and_verify_roundtrip(self) -> None:
        hashed = security.hash_password("s3cret-password")
        assert hashed != "s3cret-password"
        assert security.verify_password("s3cret-password", hashed)

    def test_wrong_password_rejected(self) -> None:
        hashed = security.hash_password("correct")
        assert not security.verify_password("incorrect", hashed)

    def test_malformed_hash_returns_false_not_error(self) -> None:
        assert not security.verify_password("anything", "not-a-bcrypt-hash")

    def test_same_password_different_hashes(self) -> None:
        # Unique salts: identical passwords must not produce identical hashes.
        assert security.hash_password("pw") != security.hash_password("pw")


class TestJWT:
    def test_access_token_roundtrip(self) -> None:
        token = security.create_access_token("user-123", "admin")
        payload = security.decode_token(token, expected_type="access")
        assert payload["sub"] == "user-123"
        assert payload["role"] == "admin"
        assert payload["jti"]

    def test_refresh_token_roundtrip(self) -> None:
        token = security.create_refresh_token("user-123")
        payload = security.decode_token(token, expected_type="refresh")
        assert payload["sub"] == "user-123"

    def test_refresh_token_rejected_as_access(self) -> None:
        """Token-type confusion must fail: refresh cannot act as access."""
        token = security.create_refresh_token("user-123")
        with pytest.raises(security.TokenError, match="Expected access"):
            security.decode_token(token, expected_type="access")

    def test_garbage_token_rejected(self) -> None:
        with pytest.raises(security.TokenError):
            security.decode_token("not.a.jwt", expected_type="access")

    def test_tampered_token_rejected(self) -> None:
        token = security.create_access_token("user-123", "user")
        tampered = token[:-2] + ("aa" if not token.endswith("aa") else "bb")
        with pytest.raises(security.TokenError):
            security.decode_token(tampered, expected_type="access")
