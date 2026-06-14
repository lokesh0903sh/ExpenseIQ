"""Tests for form validation utilities."""

import pytest

from app.utils.validators import (
    validate_username,
    validate_email,
    validate_password,
    validate_password_confirmation,
    validate_login_fields,
    validate_registration_fields,
)


class TestUsernameValidation:
    def test_empty_username(self):
        assert validate_username("") == "Username is required."

    def test_short_username(self):
        assert "at least 3" in validate_username("ab")

    def test_invalid_characters(self):
        assert validate_username("user@name") != ""

    def test_valid_username(self):
        assert validate_username("lokesh_dev") == ""


class TestEmailValidation:
    def test_empty_email(self):
        assert validate_email("") == "Email is required."

    def test_invalid_email(self):
        assert validate_email("not-an-email") != ""

    def test_valid_email(self):
        assert validate_email("user@example.com") == ""


class TestPasswordValidation:
    def test_empty_password(self):
        assert validate_password("") == "Password is required."

    def test_short_password(self):
        assert "at least 8" in validate_password("Ab1")

    def test_no_digit(self):
        assert "number" in validate_password("PasswordOnly")

    def test_no_letter(self):
        assert "letter" in validate_password("12345678")

    def test_valid_password(self):
        assert validate_password("SecurePass1") == ""


class TestRegistrationFields:
    def test_all_valid(self):
        errors = validate_registration_fields(
            "testuser", "test@example.com", "SecurePass1", "SecurePass1"
        )
        assert errors == {}

    def test_multiple_errors(self):
        errors = validate_registration_fields("", "", "", "")
        assert "username" in errors
        assert "email" in errors
        assert "password" in errors


class TestLoginFields:
    def test_empty_fields(self):
        errors = validate_login_fields("", "")
        assert "username" in errors
        assert "password" in errors

    def test_valid_fields(self):
        errors = validate_login_fields("user", "pass")
        assert errors == {}
