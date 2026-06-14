"""Tests for password hashing utilities."""

from app.utils.password import hash_password, verify_password


def test_hash_password_produces_bcrypt_hash():
    hashed = hash_password("SecurePass1")
    assert hashed.startswith("$2b$")
    assert len(hashed) > 50


def test_verify_password_correct():
    plain = "MyPassword123"
    hashed = hash_password(plain)
    assert verify_password(plain, hashed) is True


def test_verify_password_incorrect():
    hashed = hash_password("CorrectPass1")
    assert verify_password("WrongPass1", hashed) is False


def test_different_hashes_for_same_password():
    h1 = hash_password("SamePass1")
    h2 = hash_password("SamePass1")
    assert h1 != h2  # bcrypt uses unique salts
