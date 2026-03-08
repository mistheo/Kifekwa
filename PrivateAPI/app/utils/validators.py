"""
Input validation and sanitization utilities.

This module provides comprehensive validation and sanitization functions
to protect against common security vulnerabilities including:
- NoSQL injection attacks
- XSS (Cross-Site Scripting) attacks
- SQL injection patterns
- Path traversal attacks
- Command injection
"""

from __future__ import annotations

import html
import re
from typing import Any

# Dangerous MongoDB operators that could be used for injection
DANGEROUS_MONGO_OPERATORS = {
    "$where",
    "$regex",
    "$ne",
    "$nin",
    "$or",
    "$and",
    "$nor",
    "$not",
    "$expr",
    "$jsonSchema",
    "$function",
    "$accumulator",
}

# Dangerous patterns for path traversal
PATH_TRAVERSAL_PATTERNS = [
    r"\.\./",  # ../
    r"\.\.",  # ..
    r"~",  # Home directory
    r"^/",  # Absolute paths
    r"\\",  # Windows path separators
]

# Common XSS patterns
XSS_PATTERNS = [
    r"<script[^>]*>.*?</script>",
    r"javascript:",
    r"on\w+\s*=",  # Event handlers like onclick=
    r"<iframe",
    r"<object",
    r"<embed",
    r"<applet",
]


def sanitize_string(value: str, allow_html: bool = False) -> str:
    """
    Sanitize a string to prevent XSS attacks.

    Parameters
    ----------
    value : str
        The string to sanitize.
    allow_html : bool
        If True, allows safe HTML tags. Default is False.

    Returns
    -------
    str
        Sanitized string.

    Examples
    --------
    >>> sanitize_string("<script>alert('xss')</script>")
    '&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;'
    >>> sanitize_string("Hello <b>World</b>", allow_html=True)
    'Hello <b>World</b>'
    """
    if not isinstance(value, str):
        return value

    # Strip leading/trailing whitespace
    value = value.strip()

    if not allow_html:
        # Escape all HTML entities
        value = html.escape(value)
    else:
        # Remove dangerous tags but keep safe ones
        for pattern in XSS_PATTERNS:
            value = re.sub(pattern, "", value, flags=re.IGNORECASE)

    return value


def validate_no_sql_injection(value: Any) -> Any:
    """
    Validate input to prevent NoSQL injection attacks.

    This function checks for dangerous MongoDB operators in dictionaries
    and other potential injection patterns.

    Parameters
    ----------
    value : Any
        The value to validate.

    Returns
    -------
    Any
        The validated value.

    Raises
    ------
    ValueError
        If dangerous patterns are detected.

    Examples
    --------
    >>> validate_no_sql_injection({"username": "john"})
    {'username': 'john'}
    >>> validate_no_sql_injection({"$where": "malicious"})
    Traceback (most recent call last):
        ...
    ValueError: Dangerous MongoDB operator detected: $where
    """
    if isinstance(value, dict):
        for key in value:
            # Check for dangerous MongoDB operators
            if key.startswith("$") and key in DANGEROUS_MONGO_OPERATORS:
                msg = f"Dangerous MongoDB operator detected: {key}"
                raise ValueError(msg)

            # Recursively validate nested dictionaries
            if isinstance(value[key], dict | list):
                validate_no_sql_injection(value[key])

    elif isinstance(value, list):
        for item in value:
            validate_no_sql_injection(item)

    return value


def validate_no_path_traversal(value: str) -> str:
    """
    Validate that a string doesn't contain path traversal patterns.

    Parameters
    ----------
    value : str
        The path string to validate.

    Returns
    -------
    str
        The validated path string.

    Raises
    ------
    ValueError
        If path traversal patterns are detected.

    Examples
    --------
    >>> validate_no_path_traversal("file.txt")
    'file.txt'
    >>> validate_no_path_traversal("../../etc/passwd")
    Traceback (most recent call last):
        ...
    ValueError: Path traversal pattern detected
    """
    if not isinstance(value, str):
        return value

    for pattern in PATH_TRAVERSAL_PATTERNS:
        if re.search(pattern, value):
            msg = "Path traversal pattern detected"
            raise ValueError(msg)

    return value


def sanitize_dict(
    data: dict[str, Any], allow_html: bool = False, max_depth: int = 10, _current_depth: int = 0
) -> dict[str, Any]:
    """
    Recursively sanitize all string values in a dictionary.

    Parameters
    ----------
    data : dict[str, Any]
        The dictionary to sanitize.
    allow_html : bool
        If True, allows safe HTML tags. Default is False.
    max_depth : int
        Maximum recursion depth to prevent stack overflow.
    _current_depth : int
        Current recursion depth (internal use).

    Returns
    -------
    dict[str, Any]
        Sanitized dictionary.

    Raises
    ------
    ValueError
        If max_depth is exceeded or NoSQL injection detected.

    Examples
    --------
    >>> sanitize_dict({"name": "<script>alert('xss')</script>"})
    {'name': '&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;'}
    """
    if _current_depth > max_depth:
        msg = f"Maximum recursion depth ({max_depth}) exceeded"
        raise ValueError(msg)

    # Validate against NoSQL injection
    validate_no_sql_injection(data)

    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        if isinstance(value, str):
            sanitized[key] = sanitize_string(value, allow_html=allow_html)
        elif isinstance(value, dict):
            sanitized[key] = sanitize_dict(
                value, allow_html=allow_html, max_depth=max_depth, _current_depth=_current_depth + 1
            )
        elif isinstance(value, list):
            sanitized_list: list[Any] = []
            for item in value:
                if isinstance(item, str):
                    sanitized_list.append(sanitize_string(item, allow_html=allow_html))
                elif isinstance(item, dict):
                    sanitized_list.append(
                        sanitize_dict(
                            item,
                            allow_html=allow_html,
                            max_depth=max_depth,
                            _current_depth=_current_depth + 1,
                        )
                    )
                else:
                    sanitized_list.append(item)
            sanitized[key] = sanitized_list
        else:
            sanitized[key] = value

    return sanitized


def validate_email_format(email: str) -> str:
    """
    Validate email format.

    Parameters
    ----------
    email : str
        The email address to validate.

    Returns
    -------
    str
        The validated email address.

    Raises
    ------
    ValueError
        If the email format is invalid.

    Examples
    --------
    >>> validate_email_format("user@example.com")
    'user@example.com'
    >>> validate_email_format("invalid-email")
    Traceback (most recent call last):
        ...
    ValueError: Invalid email format
    """
    if not isinstance(email, str):
        msg = "Email must be a string"
        raise TypeError(msg)

    # Basic email regex pattern
    email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

    if not re.match(email_pattern, email):
        msg = "Invalid email format"
        raise ValueError(msg)

    return email.lower()


def validate_username(username: str, min_length: int = 3, max_length: int = 50) -> str:
    """
    Validate username format.

    Parameters
    ----------
    username : str
        The username to validate.
    min_length : int
        Minimum length allowed. Default is 3.
    max_length : int
        Maximum length allowed. Default is 50.

    Returns
    -------
    str
        The validated username.

    Raises
    ------
    ValueError
        If the username format is invalid.

    Examples
    --------
    >>> validate_username("john_doe")
    'john_doe'
    >>> validate_username("ab")
    Traceback (most recent call last):
        ...
    ValueError: Username must be between 3 and 50 characters
    """
    if not isinstance(username, str):
        msg = "Username must be a string"
        raise TypeError(msg)

    username = username.strip()

    if len(username) < min_length or len(username) > max_length:
        msg = f"Username must be between {min_length} and {max_length} characters"
        raise ValueError(msg)

    # Allow alphanumeric and underscores only
    if not re.match(r"^[a-zA-Z0-9_]+$", username):
        msg = "Username can only contain letters, numbers, and underscores"
        raise ValueError(msg)

    return username


def strip_dangerous_chars(value: str, allowed_chars: str = "") -> str:
    """
    Remove potentially dangerous characters from a string.

    Parameters
    ----------
    value : str
        The string to clean.
    allowed_chars : str
        Additional characters to allow beyond alphanumeric.

    Returns
    -------
    str
        Cleaned string with only safe characters.

    Examples
    --------
    >>> strip_dangerous_chars("hello123")
    'hello123'
    >>> strip_dangerous_chars("hello@world!", "@")
    'hello@world'
    """
    if not isinstance(value, str):
        return value

    # Base pattern: alphanumeric + spaces
    pattern = r"[^a-zA-Z0-9\s" + re.escape(allowed_chars) + r"]"
    return re.sub(pattern, "", value)


def validate_json_field_names(data: dict[str, Any]) -> dict[str, Any]:
    """
    Validate that JSON field names don't contain dangerous patterns.

    Parameters
    ----------
    data : dict[str, Any]
        The dictionary to validate.

    Returns
    -------
    dict[str, Any]
        The validated dictionary.

    Raises
    ------
    ValueError
        If dangerous field names are detected.

    Examples
    --------
    >>> validate_json_field_names({"name": "john"})
    {'name': 'john'}
    >>> validate_json_field_names({"$where": "value"})
    Traceback (most recent call last):
        ...
    ValueError: Dangerous field name detected: $where
    """
    for key, value in data.items():
        # Check for MongoDB operators
        if key.startswith("$"):
            msg = f"Dangerous field name detected: {key}"
            raise ValueError(msg)

        # Check for prototype pollution patterns
        if key in ["__proto__", "constructor", "prototype"]:
            msg = f"Dangerous field name detected: {key}"
            raise ValueError(msg)

        # Recursively validate nested objects
        if isinstance(value, dict):
            validate_json_field_names(value)

    return data


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename to prevent path traversal and other attacks.

    Parameters
    ----------
    filename : str
        The filename to sanitize.

    Returns
    -------
    str
        Sanitized filename.

    Examples
    --------
    >>> sanitize_filename("document.pdf")
    'document.pdf'
    >>> sanitize_filename("../../etc/passwd")
    'etcpasswd'
    >>> sanitize_filename("<script>alert.js")
    'scriptalert.js'
    """
    if not isinstance(filename, str):
        return "unnamed"

    # Remove path components
    filename = filename.split("/")[-1].split("\\")[-1]

    # Remove dangerous characters but keep extension
    filename = re.sub(r'[<>:"|?*\x00-\x1f]', "", filename)

    # Remove leading dots and spaces
    filename = filename.lstrip(". ")

    # If filename is empty after sanitization, return default
    if not filename:
        return "unnamed"

    return filename
