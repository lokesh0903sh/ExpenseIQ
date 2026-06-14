"""
Input validation utilities for authentication forms.

Returns error message strings; empty string means the field is valid.
"""

import re
from typing import Optional

EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_]{3,50}$")


def validate_username(username: str) -> str:
    """Validate username format and length."""
    username = username.strip()
    if not username:
        return "Username is required."
    if len(username) < 3:
        return "Username must be at least 3 characters."
    if len(username) > 50:
        return "Username must not exceed 50 characters."
    if not USERNAME_PATTERN.match(username):
        return "Username may only contain letters, numbers, and underscores."
    return ""


def validate_email(email: str) -> str:
    """Validate email format."""
    email = email.strip()
    if not email:
        return "Email is required."
    if len(email) > 120:
        return "Email must not exceed 120 characters."
    if not EMAIL_PATTERN.match(email):
        return "Please enter a valid email address."
    return ""


def validate_password(password: str, *, min_length: int = 8) -> str:
    """Validate password strength requirements."""
    if not password:
        return "Password is required."
    if len(password) < min_length:
        return f"Password must be at least {min_length} characters."
    if len(password) > 128:
        return "Password must not exceed 128 characters."
    if not re.search(r"[A-Za-z]", password):
        return "Password must contain at least one letter."
    if not re.search(r"\d", password):
        return "Password must contain at least one number."
    return ""


def validate_password_confirmation(password: str, confirmation: str) -> str:
    """Validate that password confirmation matches the original password."""
    if not confirmation:
        return "Please confirm your password."
    if password != confirmation:
        return "Passwords do not match."
    return ""


def validate_login_fields(username: str, password: str) -> dict[str, str]:
    """
    Validate login form fields.

    Returns:
        Dict mapping field names to error messages (only invalid fields).
    """
    errors: dict[str, str] = {}
    if not username.strip():
        errors["username"] = "Username is required."
    if not password:
        errors["password"] = "Password is required."
    return errors


def validate_registration_fields(
    username: str,
    email: str,
    password: str,
    confirmation: str,
) -> dict[str, str]:
    """
    Validate all registration form fields.

    Returns:
        Dict mapping field names to error messages (only invalid fields).
    """
    errors: dict[str, str] = {}

    username_error = validate_username(username)
    if username_error:
        errors["username"] = username_error

    email_error = validate_email(email)
    if email_error:
        errors["email"] = email_error

    password_error = validate_password(password)
    if password_error:
        errors["password"] = password_error

    confirm_error = validate_password_confirmation(password, confirmation)
    if confirm_error:
        errors["confirm_password"] = confirm_error

    return errors
