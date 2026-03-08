"""
Unit tests for input validation and sanitization utilities.

This module tests the validation functions including:
- XSS protection via HTML sanitization
- NoSQL injection prevention
- Path traversal attack prevention
- Email and username validation
- Filename sanitization
"""

from __future__ import annotations

import pytest

from app.utils.validators import (
    sanitize_dict,
    sanitize_filename,
    sanitize_string,
    strip_dangerous_chars,
    validate_email_format,
    validate_json_field_names,
    validate_no_path_traversal,
    validate_no_sql_injection,
    validate_username,
)


@pytest.mark.unit
class TestSanitizeString:
    """Tests for sanitize_string function."""

    def test_sanitize_basic_html(self) -> None:
        """
        Test that basic HTML tags are escaped by default.

        Given a string with HTML tags
        When sanitizing without allow_html
        Then HTML entities should be escaped
        """
        # Arrange
        input_str = "<script>alert('xss')</script>"

        # Act
        result = sanitize_string(input_str)

        # Assert
        assert "&lt;script&gt;" in result
        assert "&lt;/script&gt;" in result
        assert "<script>" not in result

    def test_sanitize_xss_javascript(self) -> None:
        """
        Test that JavaScript URLs are escaped.

        Given a string with javascript: protocol
        When sanitizing
        Then the protocol should be escaped
        """
        # Arrange
        input_str = "javascript:alert('xss')"

        # Act
        result = sanitize_string(input_str)

        # Assert
        assert "javascript:" not in result or "&" in result

    def test_sanitize_with_allow_html_removes_dangerous_tags(self) -> None:
        """
        Test that dangerous tags are removed when HTML is allowed.

        Given a string with script tags
        When sanitizing with allow_html=True
        Then script tags should be removed
        """
        # Arrange
        input_str = "<script>alert('xss')</script>Hello"

        # Act
        result = sanitize_string(input_str, allow_html=True)

        # Assert
        assert "<script>" not in result
        assert "Hello" in result

    def test_sanitize_with_allow_html_keeps_safe_tags(self) -> None:
        """
        Test that safe HTML tags are kept when allowed.

        Given a string with safe HTML tags
        When sanitizing with allow_html=True
        Then safe tags should be preserved
        """
        # Arrange
        input_str = "Hello <b>World</b>"

        # Act
        result = sanitize_string(input_str, allow_html=True)

        # Assert
        assert "<b>" in result
        assert "</b>" in result

    def test_sanitize_event_handlers(self) -> None:
        """
        Test that event handlers are removed when HTML is allowed.

        Given a string with onclick event handler
        When sanitizing with allow_html=True
        Then event handler should be removed
        """
        # Arrange
        input_str = "<div onclick=\"alert('xss')\">Click me</div>"

        # Act
        result = sanitize_string(input_str, allow_html=True)

        # Assert
        assert "onclick" not in result

    def test_sanitize_strips_whitespace(self) -> None:
        """
        Test that leading/trailing whitespace is stripped.

        Given a string with whitespace
        When sanitizing
        Then whitespace should be removed
        """
        # Arrange
        input_str = "  hello  "

        # Act
        result = sanitize_string(input_str)

        # Assert
        assert result == "hello"

    def test_sanitize_non_string_returns_unchanged(self) -> None:
        """
        Test that non-string values are returned unchanged.

        Given a non-string value
        When sanitizing
        Then value should be returned as-is
        """
        # Arrange
        input_val = 123

        # Act
        result = sanitize_string(input_val)  # type: ignore[arg-type]

        # Assert
        assert result == 123


@pytest.mark.unit
class TestValidateNoSqlInjection:
    """Tests for validate_no_sql_injection function."""

    def test_validate_safe_dict(self) -> None:
        """
        Test that safe dictionaries pass validation.

        Given a dictionary with safe keys
        When validating
        Then should return the dictionary unchanged
        """
        # Arrange
        safe_dict = {"username": "john", "age": 25}

        # Act
        result = validate_no_sql_injection(safe_dict)

        # Assert
        assert result == safe_dict

    def test_validate_detects_where_operator(self) -> None:
        """
        Test that $where operator is detected.

        Given a dictionary with $where key
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"$where": "malicious code"}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous MongoDB operator detected: \\$where"):
            validate_no_sql_injection(malicious_dict)

    def test_validate_detects_regex_operator(self) -> None:
        """
        Test that $regex operator is detected.

        Given a dictionary with $regex key
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"username": {"$regex": ".*"}}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous MongoDB operator detected: \\$regex"):
            validate_no_sql_injection(malicious_dict)

    def test_validate_detects_ne_operator(self) -> None:
        """
        Test that $ne operator is detected.

        Given a dictionary with $ne key
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"password": {"$ne": None}}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous MongoDB operator detected: \\$ne"):
            validate_no_sql_injection(malicious_dict)

    def test_validate_nested_dict(self) -> None:
        """
        Test validation of nested dictionaries.

        Given a nested dictionary with safe keys
        When validating
        Then should return the dictionary unchanged
        """
        # Arrange
        nested_dict = {"user": {"name": "john", "email": "john@example.com"}}

        # Act
        result = validate_no_sql_injection(nested_dict)

        # Assert
        assert result == nested_dict

    def test_validate_nested_malicious_dict(self) -> None:
        """
        Test detection of malicious operators in nested dictionaries.

        Given a nested dictionary with dangerous operator
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"user": {"name": {"$where": "1==1"}}}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous MongoDB operator detected"):
            validate_no_sql_injection(malicious_dict)

    def test_validate_list_of_dicts(self) -> None:
        """
        Test validation of lists containing dictionaries.

        Given a list of safe dictionaries
        When validating
        Then should return the list unchanged
        """
        # Arrange
        list_of_dicts = [{"name": "john"}, {"name": "jane"}]

        # Act
        result = validate_no_sql_injection(list_of_dicts)

        # Assert
        assert result == list_of_dicts

    def test_validate_list_with_malicious_dict(self) -> None:
        """
        Test detection of malicious operators in lists.

        Given a list containing a malicious dictionary
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_list = [{"name": "john"}, {"$where": "1==1"}]

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous MongoDB operator detected"):
            validate_no_sql_injection(malicious_list)


@pytest.mark.unit
class TestValidateNoPathTraversal:
    """Tests for validate_no_path_traversal function."""

    def test_validate_safe_filename(self) -> None:
        """
        Test that safe filenames pass validation.

        Given a safe filename
        When validating
        Then should return the filename unchanged
        """
        # Arrange
        filename = "document.pdf"

        # Act
        result = validate_no_path_traversal(filename)

        # Assert
        assert result == filename

    def test_validate_detects_parent_directory(self) -> None:
        """
        Test that ../ pattern is detected.

        Given a path with ../
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_path = "../etc/passwd"

        # Act & Assert
        with pytest.raises(ValueError, match="Path traversal pattern detected"):
            validate_no_path_traversal(malicious_path)

    def test_validate_detects_double_dot(self) -> None:
        """
        Test that .. pattern is detected.

        Given a path with ..
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_path = "../../etc/passwd"

        # Act & Assert
        with pytest.raises(ValueError, match="Path traversal pattern detected"):
            validate_no_path_traversal(malicious_path)

    def test_validate_detects_home_directory(self) -> None:
        """
        Test that tilde (~) is detected.

        Given a path with ~
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_path = "~/private/file.txt"

        # Act & Assert
        with pytest.raises(ValueError, match="Path traversal pattern detected"):
            validate_no_path_traversal(malicious_path)

    def test_validate_detects_absolute_path(self) -> None:
        """
        Test that absolute paths are detected.

        Given an absolute path
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_path = "/etc/passwd"

        # Act & Assert
        with pytest.raises(ValueError, match="Path traversal pattern detected"):
            validate_no_path_traversal(malicious_path)

    def test_validate_detects_windows_separator(self) -> None:
        """
        Test that Windows path separators are detected.

        Given a path with backslash
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_path = "..\\windows\\system32"

        # Act & Assert
        with pytest.raises(ValueError, match="Path traversal pattern detected"):
            validate_no_path_traversal(malicious_path)

    def test_validate_non_string_returns_unchanged(self) -> None:
        """
        Test that non-string values are returned unchanged.

        Given a non-string value
        When validating
        Then should return value as-is
        """
        # Arrange
        input_val = 123

        # Act
        result = validate_no_path_traversal(input_val)  # type: ignore[arg-type]

        # Assert
        assert result == 123


@pytest.mark.unit
class TestSanitizeDict:
    """Tests for sanitize_dict function."""

    def test_sanitize_simple_dict(self) -> None:
        """
        Test sanitization of simple dictionary.

        Given a dictionary with HTML in values
        When sanitizing
        Then HTML should be escaped
        """
        # Arrange
        input_dict = {"name": "<script>alert('xss')</script>"}

        # Act
        result = sanitize_dict(input_dict)

        # Assert
        assert "&lt;script&gt;" in result["name"]
        assert "<script>" not in result["name"]

    def test_sanitize_nested_dict(self) -> None:
        """
        Test sanitization of nested dictionary.

        Given a nested dictionary with HTML
        When sanitizing
        Then all nested values should be escaped
        """
        # Arrange
        input_dict = {"user": {"name": "<b>John</b>", "bio": "<script>xss</script>"}}

        # Act
        result = sanitize_dict(input_dict)

        # Assert
        assert "&lt;b&gt;" in result["user"]["name"]
        assert "&lt;script&gt;" in result["user"]["bio"]

    def test_sanitize_dict_with_list(self) -> None:
        """
        Test sanitization of dictionary containing lists.

        Given a dictionary with list of strings
        When sanitizing
        Then list items should be sanitized
        """
        # Arrange
        input_dict = {"tags": ["<script>xss</script>", "normal tag"]}

        # Act
        result = sanitize_dict(input_dict)

        # Assert
        assert "&lt;script&gt;" in result["tags"][0]
        assert result["tags"][1] == "normal tag"

    def test_sanitize_dict_with_allow_html(self) -> None:
        """
        Test sanitization with HTML allowed.

        Given a dictionary with HTML
        When sanitizing with allow_html=True
        Then dangerous tags should be removed but safe ones kept
        """
        # Arrange
        input_dict = {"content": "<b>Bold</b> <script>xss</script>"}

        # Act
        result = sanitize_dict(input_dict, allow_html=True)

        # Assert
        assert "<b>" in result["content"]
        assert "<script>" not in result["content"]

    def test_sanitize_dict_validates_nosql_injection(self) -> None:
        """
        Test that NoSQL injection is detected during sanitization.

        Given a dictionary with dangerous MongoDB operator
        When sanitizing
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"$where": "malicious"}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous MongoDB operator detected"):
            sanitize_dict(malicious_dict)

    def test_sanitize_dict_max_depth_exceeded(self) -> None:
        """
        Test that maximum recursion depth is enforced.

        Given deeply nested dictionary exceeding max_depth
        When sanitizing
        Then should raise ValueError
        """
        # Arrange
        deep_dict = {"level1": {"level2": {"level3": {"level4": "value"}}}}

        # Act & Assert
        with pytest.raises(ValueError, match="Maximum recursion depth"):
            sanitize_dict(deep_dict, max_depth=2)

    def test_sanitize_dict_preserves_non_string_values(self) -> None:
        """
        Test that non-string values are preserved.

        Given a dictionary with mixed types
        When sanitizing
        Then non-string values should remain unchanged
        """
        # Arrange
        input_dict = {"name": "John", "age": 25, "active": True, "score": 98.5}

        # Act
        result = sanitize_dict(input_dict)

        # Assert
        assert result["age"] == 25
        assert result["active"] is True
        assert result["score"] == 98.5


@pytest.mark.unit
class TestValidateEmailFormat:
    """Tests for validate_email_format function."""

    def test_validate_valid_email(self) -> None:
        """
        Test validation of valid email addresses.

        Given valid email addresses
        When validating
        Then should return lowercase email
        """
        # Arrange
        valid_emails = [
            "user@example.com",
            "john.doe@company.co.uk",
            "test+tag@domain.com",
        ]

        # Act & Assert
        for email in valid_emails:
            result = validate_email_format(email)
            assert result == email.lower()

    def test_validate_email_converts_to_lowercase(self) -> None:
        """
        Test that emails are converted to lowercase.

        Given an email with uppercase letters
        When validating
        Then should return lowercase version
        """
        # Arrange
        email = "User@Example.COM"

        # Act
        result = validate_email_format(email)

        # Assert
        assert result == "user@example.com"

    def test_validate_invalid_email_no_at(self) -> None:
        """
        Test rejection of email without @ symbol.

        Given an email without @
        When validating
        Then should raise ValueError
        """
        # Arrange
        invalid_email = "notanemail.com"

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid email format"):
            validate_email_format(invalid_email)

    def test_validate_invalid_email_no_domain(self) -> None:
        """
        Test rejection of email without domain.

        Given an email without domain
        When validating
        Then should raise ValueError
        """
        # Arrange
        invalid_email = "user@"

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid email format"):
            validate_email_format(invalid_email)

    def test_validate_invalid_email_no_tld(self) -> None:
        """
        Test rejection of email without TLD.

        Given an email without TLD
        When validating
        Then should raise ValueError
        """
        # Arrange
        invalid_email = "user@domain"

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid email format"):
            validate_email_format(invalid_email)

    def test_validate_non_string_email(self) -> None:
        """
        Test rejection of non-string email.

        Given a non-string value
        When validating
        Then should raise ValueError
        """
        # Arrange
        invalid_email = 12345

        # Act & Assert
        with pytest.raises(TypeError, match="Email must be a string"):
            validate_email_format(invalid_email)  # type: ignore[arg-type]


@pytest.mark.unit
class TestValidateUsername:
    """Tests for validate_username function."""

    def test_validate_valid_username(self) -> None:
        """
        Test validation of valid usernames.

        Given valid usernames
        When validating
        Then should return username unchanged
        """
        # Arrange
        valid_usernames = ["john_doe", "user123", "test_user_99"]

        # Act & Assert
        for username in valid_usernames:
            result = validate_username(username)
            assert result == username

    def test_validate_username_too_short(self) -> None:
        """
        Test rejection of username below minimum length.

        Given a username with 2 characters
        When validating
        Then should raise ValueError
        """
        # Arrange
        short_username = "ab"

        # Act & Assert
        with pytest.raises(ValueError, match="Username must be between 3 and 50 characters"):
            validate_username(short_username)

    def test_validate_username_too_long(self) -> None:
        """
        Test rejection of username exceeding maximum length.

        Given a username with 51 characters
        When validating
        Then should raise ValueError
        """
        # Arrange
        long_username = "a" * 51

        # Act & Assert
        with pytest.raises(ValueError, match="Username must be between 3 and 50 characters"):
            validate_username(long_username)

    def test_validate_username_with_special_chars(self) -> None:
        """
        Test rejection of username with special characters.

        Given a username with special characters
        When validating
        Then should raise ValueError
        """
        # Arrange
        invalid_username = "user@name"

        # Act & Assert
        with pytest.raises(ValueError, match="Username can only contain"):
            validate_username(invalid_username)

    def test_validate_username_with_spaces(self) -> None:
        """
        Test rejection of username with spaces.

        Given a username with spaces
        When validating
        Then should raise ValueError
        """
        # Arrange
        invalid_username = "user name"

        # Act & Assert
        with pytest.raises(ValueError, match="Username can only contain"):
            validate_username(invalid_username)

    def test_validate_username_strips_whitespace(self) -> None:
        """
        Test that leading/trailing whitespace is stripped.

        Given a username with whitespace
        When validating
        Then whitespace should be removed
        """
        # Arrange
        username = "  john_doe  "

        # Act
        result = validate_username(username)

        # Assert
        assert result == "john_doe"

    def test_validate_custom_length_constraints(self) -> None:
        """
        Test validation with custom length constraints.

        Given custom min/max length
        When validating
        Then should enforce custom constraints
        """
        # Arrange
        username = "abc"

        # Act & Assert
        with pytest.raises(ValueError, match="Username must be between 5 and 10 characters"):
            validate_username(username, min_length=5, max_length=10)

    def test_validate_non_string_username(self) -> None:
        """
        Test rejection of non-string username.

        Given a non-string value
        When validating
        Then should raise ValueError
        """
        # Arrange
        invalid_username = 12345

        # Act & Assert
        with pytest.raises(TypeError, match="Username must be a string"):
            validate_username(invalid_username)  # type: ignore[arg-type]


@pytest.mark.unit
class TestStripDangerousChars:
    """Tests for strip_dangerous_chars function."""

    def test_strip_basic_alphanumeric(self) -> None:
        """
        Test that alphanumeric characters are preserved.

        Given alphanumeric string
        When stripping dangerous characters
        Then should return unchanged
        """
        # Arrange
        input_str = "hello123"

        # Act
        result = strip_dangerous_chars(input_str)

        # Assert
        assert result == "hello123"

    def test_strip_special_chars(self) -> None:
        """
        Test that special characters are removed.

        Given string with special characters
        When stripping dangerous characters
        Then special chars should be removed
        """
        # Arrange
        input_str = "hello@world!#$%"

        # Act
        result = strip_dangerous_chars(input_str)

        # Assert
        assert result == "helloworld"

    def test_strip_with_allowed_chars(self) -> None:
        """
        Test that allowed characters are preserved.

        Given string with special characters
        When stripping with allowed_chars
        Then allowed chars should be preserved
        """
        # Arrange
        input_str = "hello@world!"

        # Act
        result = strip_dangerous_chars(input_str, allowed_chars="@")

        # Assert
        assert result == "hello@world"
        assert "!" not in result

    def test_strip_preserves_spaces(self) -> None:
        """
        Test that spaces are preserved.

        Given string with spaces
        When stripping dangerous characters
        Then spaces should be preserved
        """
        # Arrange
        input_str = "hello world test"

        # Act
        result = strip_dangerous_chars(input_str)

        # Assert
        assert result == "hello world test"

    def test_strip_non_string_returns_unchanged(self) -> None:
        """
        Test that non-string values are returned unchanged.

        Given a non-string value
        When stripping dangerous characters
        Then should return value as-is
        """
        # Arrange
        input_val = 123

        # Act
        result = strip_dangerous_chars(input_val)  # type: ignore[arg-type]

        # Assert
        assert result == 123


@pytest.mark.unit
class TestValidateJsonFieldNames:
    """Tests for validate_json_field_names function."""

    def test_validate_safe_field_names(self) -> None:
        """
        Test validation of safe field names.

        Given dictionary with safe field names
        When validating
        Then should return dictionary unchanged
        """
        # Arrange
        safe_dict = {"name": "john", "email": "john@example.com"}

        # Act
        result = validate_json_field_names(safe_dict)

        # Assert
        assert result == safe_dict

    def test_validate_detects_mongodb_operator(self) -> None:
        """
        Test detection of MongoDB operators in field names.

        Given dictionary with $ prefixed field name
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"$where": "value"}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous field name detected: \\$where"):
            validate_json_field_names(malicious_dict)

    def test_validate_detects_proto(self) -> None:
        """
        Test detection of __proto__ pollution.

        Given dictionary with __proto__ field
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"__proto__": "value"}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous field name detected: __proto__"):
            validate_json_field_names(malicious_dict)

    def test_validate_detects_constructor(self) -> None:
        """
        Test detection of constructor pollution.

        Given dictionary with constructor field
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"constructor": "value"}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous field name detected: constructor"):
            validate_json_field_names(malicious_dict)

    def test_validate_detects_prototype(self) -> None:
        """
        Test detection of prototype pollution.

        Given dictionary with prototype field
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"prototype": "value"}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous field name detected: prototype"):
            validate_json_field_names(malicious_dict)

    def test_validate_nested_dict(self) -> None:
        """
        Test validation of nested dictionaries.

        Given nested dictionary with safe field names
        When validating
        Then should return dictionary unchanged
        """
        # Arrange
        nested_dict = {"user": {"name": "john", "settings": {"theme": "dark"}}}

        # Act
        result = validate_json_field_names(nested_dict)

        # Assert
        assert result == nested_dict

    def test_validate_nested_malicious_field(self) -> None:
        """
        Test detection of malicious field names in nested dictionaries.

        Given nested dictionary with dangerous field
        When validating
        Then should raise ValueError
        """
        # Arrange
        malicious_dict = {"user": {"name": "john", "__proto__": "malicious"}}

        # Act & Assert
        with pytest.raises(ValueError, match="Dangerous field name detected"):
            validate_json_field_names(malicious_dict)


@pytest.mark.unit
class TestSanitizeFilename:
    """Tests for sanitize_filename function."""

    def test_sanitize_safe_filename(self) -> None:
        """
        Test sanitization of safe filename.

        Given a safe filename
        When sanitizing
        Then should return unchanged
        """
        # Arrange
        filename = "document.pdf"

        # Act
        result = sanitize_filename(filename)

        # Assert
        assert result == "document.pdf"

    def test_sanitize_removes_path_components(self) -> None:
        """
        Test removal of path components from filename.

        Given filename with path
        When sanitizing
        Then path should be removed
        """
        # Arrange
        filename = "../../etc/passwd"

        # Act
        result = sanitize_filename(filename)

        # Assert
        assert "/" not in result
        assert ".." not in result

    def test_sanitize_removes_dangerous_chars(self) -> None:
        """
        Test removal of dangerous characters.

        Given filename with dangerous characters
        When sanitizing
        Then dangerous chars should be removed
        """
        # Arrange
        filename = "<script>alert.js"

        # Act
        result = sanitize_filename(filename)

        # Assert
        assert "<" not in result
        assert ">" not in result
        assert "alert.js" in result

    def test_sanitize_windows_path(self) -> None:
        """
        Test sanitization of Windows path.

        Given Windows path
        When sanitizing
        Then should extract filename only
        """
        # Arrange
        filename = "C:\\Users\\Admin\\document.pdf"

        # Act
        result = sanitize_filename(filename)

        # Assert
        assert result == "document.pdf"
        assert "\\" not in result

    def test_sanitize_removes_leading_dots(self) -> None:
        """
        Test removal of leading dots.

        Given filename starting with dots
        When sanitizing
        Then leading dots should be removed
        """
        # Arrange
        filename = "...file.txt"

        # Act
        result = sanitize_filename(filename)

        # Assert
        assert not result.startswith(".")
        assert "file.txt" in result

    def test_sanitize_empty_filename_returns_default(self) -> None:
        """
        Test that empty filename returns default.

        Given empty or invalid filename
        When sanitizing
        Then should return 'unnamed'
        """
        # Arrange
        filenames = ["", "...", "///"]

        # Act & Assert
        for filename in filenames:
            result = sanitize_filename(filename)
            assert result == "unnamed"

    def test_sanitize_non_string_returns_default(self) -> None:
        """
        Test that non-string returns default.

        Given non-string value
        When sanitizing
        Then should return 'unnamed'
        """
        # Arrange
        filename = 12345

        # Act
        result = sanitize_filename(filename)  # type: ignore[arg-type]

        # Assert
        assert result == "unnamed"

    def test_sanitize_preserves_extension(self) -> None:
        """
        Test that file extension is preserved.

        Given filename with extension
        When sanitizing
        Then extension should be preserved
        """
        # Arrange
        filename = "my<>file.pdf"

        # Act
        result = sanitize_filename(filename)

        # Assert
        assert result.endswith(".pdf")
        assert "<" not in result
        assert ">" not in result
