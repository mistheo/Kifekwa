"""
Unit tests for model exceptions.

This module contains comprehensive tests for all custom exceptions
defined in app.core.exceptions.models.
"""

import pytest

from app.core.exceptions.models import (
    DocumentAlreadyDeletedException,
    DocumentNotDeletedException,
    DocumentNotFoundException,
    InvalidDocumentAttributeException,
    SoftDeletedDocumentException,
    SoftDeleteNotActivatedException,
)

# ==========================================================================
# TESTS - SoftDeleteNotActivatedException
# ==========================================================================


@pytest.mark.unit
class TestSoftDeleteNotActivatedException:
    """Tests for SoftDeleteNotActivatedException."""

    def test_exception_message(self) -> None:
        """
        Test that exception message is formatted correctly.

        Given a model name
        When raising SoftDeleteNotActivatedException
        Then the message should indicate soft-delete is not activated
        """
        exc = SoftDeleteNotActivatedException("Article")

        assert str(exc) == "Article does not have soft-delete activated"

    def test_exception_attributes(self) -> None:
        """
        Test that exception stores model_name attribute.

        Given a model name
        When creating the exception
        Then model_name should be accessible
        """
        exc = SoftDeleteNotActivatedException("Article")

        assert exc.model_name == "Article"

    def test_exception_with_details(self) -> None:
        """
        Test that exception accepts optional details.

        Given details dict
        When creating the exception
        Then details should be stored
        """
        details = {"reason": "Model configuration", "code": "SOFT_DELETE_DISABLED"}
        exc = SoftDeleteNotActivatedException("Article", details=details)

        assert exc.details == details
        assert exc.model_name == "Article"

    def test_exception_is_raisable(self) -> None:
        """
        Test that exception can be raised and caught.

        Given the exception
        When raising it
        Then it should be catchable
        """
        msg = "Article"
        with pytest.raises(SoftDeleteNotActivatedException) as exc_info:
            raise SoftDeleteNotActivatedException(msg)

        assert exc_info.value.model_name == "Article"


# ==========================================================================
# TESTS - InvalidDocumentAttributeException
# ==========================================================================


@pytest.mark.unit
class TestInvalidDocumentAttributeException:
    """Tests for InvalidDocumentAttributeException."""

    def test_exception_message(self) -> None:
        """
        Test that exception message is formatted correctly.

        Given model name, attribute name, and reason
        When raising InvalidDocumentAttributeException
        Then the message should include all details
        """
        exc = InvalidDocumentAttributeException(
            "Article",
            "title",
            "Title cannot be empty",
        )

        assert str(exc) == "Article.title is invalid: Title cannot be empty"

    def test_exception_attributes(self) -> None:
        """
        Test that exception stores all attributes.

        Given model name, attribute name, and reason
        When creating the exception
        Then all attributes should be accessible
        """
        exc = InvalidDocumentAttributeException(
            "Article",
            "title",
            "Title cannot be empty",
        )

        assert exc.model_name == "Article"
        assert exc.attribute_name == "title"
        assert exc.reason == "Title cannot be empty"

    def test_exception_with_details(self) -> None:
        """
        Test that exception accepts optional details.

        Given details dict
        When creating the exception
        Then details should be stored
        """
        details = {"value": "", "constraint": "min_length: 1"}
        exc = InvalidDocumentAttributeException(
            "Article",
            "title",
            "Title cannot be empty",
            details=details,
        )

        assert exc.details == details

    def test_exception_is_raisable(self) -> None:
        """
        Test that exception can be raised and caught.

        Given the exception
        When raising it
        Then it should be catchable with correct attributes
        """
        msg = "Article"
        with pytest.raises(InvalidDocumentAttributeException) as exc_info:
            raise InvalidDocumentAttributeException(
                msg,
                "title",
                "Title cannot be empty",
            )

        assert exc_info.value.model_name == "Article"
        assert exc_info.value.attribute_name == "title"
        assert exc_info.value.reason == "Title cannot be empty"


# ==========================================================================
# TESTS - DocumentNotFoundException
# ==========================================================================


@pytest.mark.unit
class TestDocumentNotFoundException:
    """Tests for DocumentNotFoundException."""

    def test_exception_message(self) -> None:
        """
        Test that exception message is formatted correctly.

        Given model name and identifier
        When raising DocumentNotFoundException
        Then the message should indicate document not found
        """
        exc = DocumentNotFoundException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
        )

        expected = "Article with identifier '550e8400-e29b-41d4-a716-446655440000' not found"
        assert str(exc) == expected

    def test_exception_attributes(self) -> None:
        """
        Test that exception stores all attributes.

        Given model name and identifier
        When creating the exception
        Then all attributes should be accessible
        """
        exc = DocumentNotFoundException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
        )

        assert exc.model_name == "Article"
        assert exc.identifier == "550e8400-e29b-41d4-a716-446655440000"

    def test_exception_with_details(self) -> None:
        """
        Test that exception accepts optional details.

        Given details dict
        When creating the exception
        Then details should be stored
        """
        details = {"query": {"public_id": "550e8400..."}, "collection": "articles"}
        exc = DocumentNotFoundException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
            details=details,
        )

        assert exc.details == details

    def test_exception_is_raisable(self) -> None:
        """
        Test that exception can be raised and caught.

        Given the exception
        When raising it
        Then it should be catchable with correct attributes
        """
        msg = "Article"
        with pytest.raises(DocumentNotFoundException) as exc_info:
            raise DocumentNotFoundException(
                msg,
                "550e8400-e29b-41d4-a716-446655440000",
            )

        assert exc_info.value.model_name == "Article"
        assert exc_info.value.identifier == "550e8400-e29b-41d4-a716-446655440000"


# ==========================================================================
# TESTS - SoftDeletedDocumentException
# ==========================================================================


@pytest.mark.unit
class TestSoftDeletedDocumentException:
    """Tests for SoftDeletedDocumentException."""

    def test_exception_message(self) -> None:
        """
        Test that exception message is formatted correctly.

        Given model name and identifier
        When raising SoftDeletedDocumentException
        Then the message should indicate document is deleted
        """
        exc = SoftDeletedDocumentException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
        )

        expected = "Article with identifier '550e8400-e29b-41d4-a716-446655440000' has been deleted"
        assert str(exc) == expected

    def test_exception_attributes(self) -> None:
        """
        Test that exception stores all attributes.

        Given model name and identifier
        When creating the exception
        Then all attributes should be accessible
        """
        exc = SoftDeletedDocumentException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
        )

        assert exc.model_name == "Article"
        assert exc.identifier == "550e8400-e29b-41d4-a716-446655440000"

    def test_exception_with_details(self) -> None:
        """
        Test that exception accepts optional details.

        Given details dict
        When creating the exception
        Then details should be stored
        """
        details = {"deleted_at": "2024-01-15T10:30:00Z", "deleted_by": "user_123"}
        exc = SoftDeletedDocumentException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
            details=details,
        )

        assert exc.details == details

    def test_exception_is_raisable(self) -> None:
        """
        Test that exception can be raised and caught.

        Given the exception
        When raising it
        Then it should be catchable with correct attributes
        """
        msg = "Article"
        with pytest.raises(SoftDeletedDocumentException) as exc_info:
            raise SoftDeletedDocumentException(
                msg,
                "550e8400-e29b-41d4-a716-446655440000",
            )

        assert exc_info.value.model_name == "Article"
        assert exc_info.value.identifier == "550e8400-e29b-41d4-a716-446655440000"


# ==========================================================================
# TESTS - DocumentAlreadyDeletedException
# ==========================================================================


@pytest.mark.unit
class TestDocumentAlreadyDeletedException:
    """Tests for DocumentAlreadyDeletedException."""

    def test_exception_message(self) -> None:
        """
        Test that exception message is formatted correctly.

        Given model name and identifier
        When raising DocumentAlreadyDeletedException
        Then the message should indicate document is already deleted
        """
        exc = DocumentAlreadyDeletedException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
        )

        expected = (
            "Article with identifier '550e8400-e29b-41d4-a716-446655440000' is already deleted"
        )
        assert str(exc) == expected

    def test_exception_attributes(self) -> None:
        """
        Test that exception stores all attributes.

        Given model name and identifier
        When creating the exception
        Then all attributes should be accessible
        """
        exc = DocumentAlreadyDeletedException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
        )

        assert exc.model_name == "Article"
        assert exc.identifier == "550e8400-e29b-41d4-a716-446655440000"

    def test_exception_with_details(self) -> None:
        """
        Test that exception accepts optional details.

        Given details dict
        When creating the exception
        Then details should be stored
        """
        details = {"is_active": False, "deleted_at": "2024-01-15T10:30:00Z"}
        exc = DocumentAlreadyDeletedException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
            details=details,
        )

        assert exc.details == details

    def test_exception_is_raisable(self) -> None:
        """
        Test that exception can be raised and caught.

        Given the exception
        When raising it
        Then it should be catchable with correct attributes
        """
        msg = "Article"
        with pytest.raises(DocumentAlreadyDeletedException) as exc_info:
            raise DocumentAlreadyDeletedException(
                msg,
                "550e8400-e29b-41d4-a716-446655440000",
            )

        assert exc_info.value.model_name == "Article"
        assert exc_info.value.identifier == "550e8400-e29b-41d4-a716-446655440000"


# ==========================================================================
# TESTS - DocumentNotDeletedException
# ==========================================================================


@pytest.mark.unit
class TestDocumentNotDeletedException:
    """Tests for DocumentNotDeletedException."""

    def test_exception_message(self) -> None:
        """
        Test that exception message is formatted correctly.

        Given model name and identifier
        When raising DocumentNotDeletedException
        Then the message should indicate document is not deleted
        """
        exc = DocumentNotDeletedException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
        )

        expected = "Article with identifier '550e8400-e29b-41d4-a716-446655440000' is not deleted"
        assert str(exc) == expected

    def test_exception_attributes(self) -> None:
        """
        Test that exception stores all attributes.

        Given model name and identifier
        When creating the exception
        Then all attributes should be accessible
        """
        exc = DocumentNotDeletedException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
        )

        assert exc.model_name == "Article"
        assert exc.identifier == "550e8400-e29b-41d4-a716-446655440000"

    def test_exception_with_details(self) -> None:
        """
        Test that exception accepts optional details.

        Given details dict
        When creating the exception
        Then details should be stored
        """
        details = {"is_active": True, "deleted_at": None}
        exc = DocumentNotDeletedException(
            "Article",
            "550e8400-e29b-41d4-a716-446655440000",
            details=details,
        )

        assert exc.details == details

    def test_exception_is_raisable(self) -> None:
        """
        Test that exception can be raised and caught.

        Given the exception
        When raising it
        Then it should be catchable with correct attributes
        """
        msg = "Article"
        with pytest.raises(DocumentNotDeletedException) as exc_info:
            raise DocumentNotDeletedException(
                msg,
                "550e8400-e29b-41d4-a716-446655440000",
            )

        assert exc_info.value.model_name == "Article"
        assert exc_info.value.identifier == "550e8400-e29b-41d4-a716-446655440000"
