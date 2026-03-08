"""
Base document class for kifekwa framework.

This module contains BaseFastForgeDocument, the foundation class for all
MongoDB documents in the kifekwa framework. It provides automatic handling
of public IDs, timestamps, ownership, and soft delete functionality.
"""

from datetime import UTC, datetime
from typing import Any, ClassVar, Self
from uuid import UUID, uuid4

from beanie import Document, Insert, PydanticObjectId, Replace, Save, Update, before_event
from pydantic import Field
from pymongo import ASCENDING, DESCENDING, IndexModel

from app.core.context.user_context import get_current_user_from_context
from app.core.exceptions.models import (
    DocumentAlreadyDeletedException,
    DocumentNotDeletedException,
    DocumentNotFoundException,
    InvalidDocumentAttributeException,
    SoftDeleteNotActivatedException,
)


class BaseFastForgeDocument(Document):
    """
    Universal base model for all kifekwa MongoDB documents.

    This class provides common functionality inherited by all models:
    - Dual ID system (internal MongoDB ObjectId + public UUID)
    - Automatic timestamp management (created_at, updated_at)
    - Ownership tracking (owner_id, created_by)
    - Soft delete support (is_active, deleted_at, deleted_by)
    - Automatic hooks for lifecycle events

    The internal `id` (ObjectId) is never exposed in APIs. Only `public_id`
    (UUID) is used for external references and URLs.

    Parameters
    ----------
    public_id : UUID, optional
        Public identifier exposed in API. Auto-generated if not provided.
    created_at : datetime, optional
        Creation timestamp. Auto-set on insert.
    updated_at : datetime, optional
        Last modification timestamp. Auto-updated on save/update.
    created_by : PydanticObjectId, optional
        ID of the user who created this document.
    owner_id : PydanticObjectId, optional
        ID of the current owner. Initially set to created_by.
    is_active : bool, optional
        Soft delete flag. True = active, False = deleted. Default True.
    deleted_at : datetime, optional
        Timestamp when document was soft-deleted.
    deleted_by : PydanticObjectId, optional
        ID of the user who deleted this document.

    Attributes
    ----------
    _soft_delete_enabled : ClassVar[bool]
        Class-level flag to enable/disable soft delete. Default True.
        Override in subclasses to change behavior.
    _ownership_transfer_enabled : ClassVar[bool]
        Class-level flag to enable/disable ownership transfer. Default True.
        Override in subclasses to change behavior.

    Examples
    --------
    Define a new model inheriting from BaseFastForgeDocument:

    >>> class Article(BaseFastForgeDocument):
    ...     title: str
    ...     content: str
    ...
    ...     class Settings:
    ...         name = "articles"

    Create and save a document:

    >>> article = Article(
    ...     title="My Article",
    ...     content="Content here",
    ...     created_by=user_id,
    ...     owner_id=user_id,
    ... )
    >>> await article.insert()
    >>> print(article.public_id)  # UUID auto-generated
    >>> print(article.created_at)  # Timestamp auto-set

    Notes
    -----
    - The `id` field (MongoDB ObjectId) is inherited from Beanie's Document
    - Hooks automatically manage timestamps on insert/update
    - Use `safe_delete()` for soft delete, `delete()` for hard delete
    """

    # ==========================================================================
    # CLASS CONFIGURATION
    # ==========================================================================

    _soft_delete_enabled: ClassVar[bool] = True
    """Enable soft delete by default. Override in subclasses if needed."""

    _ownership_transfer_enabled: ClassVar[bool] = True
    """Enable ownership transfer by default. Override in subclasses if needed."""

    # ==========================================================================
    # IDENTIFIERS
    # ==========================================================================

    public_id: UUID = Field(
        default_factory=uuid4,
        description="Public identifier exposed in API (UUID v4)",
    )
    """
    Public UUID exposed in API responses and URLs.

    This is the only identifier that should be exposed externally.
    The internal MongoDB ObjectId (`id`) should never be exposed.
    Auto-generated using UUID v4 if not provided.
    """

    # ==========================================================================
    # TIMESTAMP FIELDS
    # ==========================================================================

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Document creation timestamp (UTC)",
    )
    """
    Timestamp when the document was created.

    Automatically set to current UTC time on insert. This value should
    represent when the document was first created, not when it was last
    modified.
    """

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Last modification timestamp (UTC)",
    )
    """
    Timestamp of the last modification to the document.

    Automatically updated to current UTC time on any save, replace, or
    update operation. Initially set to the same value as created_at.
    """

    # ==========================================================================
    # OWNERSHIP FIELDS
    # ==========================================================================

    created_by: PydanticObjectId | None = Field(
        default=None,
        description="ID of the user who created this document",
    )
    """
    Reference to the user who originally created this document.

    This value:
    - Must be set before document insertion
    - Should never change after creation
    - Is used to initialize owner_id automatically
    - Can be used for audit trails and attribution

    The created_by field is distinct from owner_id to preserve the
    original creator even when ownership is transferred.
    """

    owner_id: PydanticObjectId | None = Field(
        default=None,
        description="ID of the current owner",
    )
    """
    Reference to the current owner of this document.

    This value:
    - Is automatically set to created_by on insert
    - Can be transferred to another user (if enabled)
    - Determines who has ownership permissions
    - Is used for ownership-based queries and filters
    """

    # ==========================================================================
    # SOFT DELETE
    # ==========================================================================

    is_active: bool = Field(
        default=True,
        description="Soft delete flag (True=active, False=deleted)",
    )
    """
    Soft delete indicator.

    - True: Document is active and visible
    - False: Document is soft-deleted and hidden from normal queries
    """

    deleted_at: datetime | None = Field(
        default=None,
        description="Timestamp when document was soft-deleted",
    )
    """Timestamp of soft deletion. None if document is active."""

    deleted_by: PydanticObjectId | None = Field(
        default=None,
        description="ID of the user who deleted this document",
    )
    """Reference to the user who soft-deleted this document."""

    # ==========================================================================
    # BEANIE SETTINGS
    # ==========================================================================

    class Settings:
        """
        Beanie document settings.

        Subclasses should override this to set collection name and indexes.
        """

        # Enable state management for change tracking
        use_state_management = True

        # Validate data on save operations
        validate_on_save = True

        # Base indexes - inherited by all subclasses
        indexes: ClassVar[list[IndexModel]] = [
            IndexModel([("public_id", ASCENDING)], unique=True),
            IndexModel([("owner_id", ASCENDING)]),
            IndexModel([("created_at", DESCENDING)]),
            IndexModel([("is_active", ASCENDING)]),
            IndexModel([("owner_id", ASCENDING), ("is_active", ASCENDING)]),
            IndexModel([("owner_id", ASCENDING), ("created_at", DESCENDING)]),
        ]

    # ==========================================================================
    # LIFECYCLE HOOKS
    # ==========================================================================

    @before_event(Insert)
    async def _set_public_uuid_on_insert(self) -> None:
        """
        Generate public_id on insert.

        This hook is automatically called before any insert operation.
        It ensure the public_id is generated if not provided

        Notes
        -----
        This hook is inherited by all subclasses due to Python's MRO.
        """
        # Generate public_id if not set
        if self.public_id is None:
            self.public_id = uuid4()

    @before_event(Insert)
    async def _set_timestamps_on_insert(self) -> None:
        """
        Set both timestamps before document insertion.

        This hook ensures that both created_at and updated_at are set
        to the current UTC time when a document is first inserted into
        the database.

        Notes
        -----
        - Called automatically by Beanie before Insert operations
        - Both timestamps are set to the same value on creation
        - Inherited by all subclasses through Python's MRO
        - This is an internal hook and should not be called directly
        """
        now = datetime.now(UTC)
        self.created_at = now
        self.updated_at = now

    @before_event(Save, Replace, Update)
    async def _update_timestamp_on_modification(self) -> None:
        """
        Update the updated_at timestamp before any modification.

        This hook ensures that updated_at reflects the time of the last
        modification whenever the document is saved, replaced, or updated.

        Notes
        -----
        - Called automatically by Beanie before Save/Replace/Update
        - Only updates updated_at, not created_at
        - Inherited by all subclasses through Python's MRO
        - This is an internal hook and should not be called directly
        """
        self.updated_at = datetime.now(UTC)

    @before_event(Insert)
    async def _set_owner_id_from_created_by_on_insert(self) -> None:
        """
        Set owner_id from created_by before document insertion.

        This hook ensures that the owner_id is initialized with the
        created_by value when a document is first created. This establishes
        initial ownership while preserving the creator's identity.

        If created_by is not explicitly set, this hook will automatically
        retrieve the current user from the request context (set by
        AuthenticationMiddleware) and use it to populate both created_by
        and owner_id fields.

        Raises
        ------
        InvalidDocumentAttributeException
            If created_by is None and no authenticated user is found in context.

        Notes
        -----
        - Called automatically by Beanie before Insert operations
        - Auto-populates created_by from current user context if not set
        - Sets owner_id = created_by to establish initial ownership
        - Inherited by all subclasses through Python's MRO
        - This is an internal hook and should not be called directly

        Examples
        --------
        With explicit created_by:
        >>> article = Article(title="My Article", created_by=user_id)
        >>> await article.insert()  # Uses provided created_by

        With authenticated user context (automatic):
        >>> # User authenticated via AuthenticationMiddleware
        >>> article = Article(title="My Article")
        >>> await article.insert()  # Auto-sets created_by from context
        """
        # Auto-populate created_by from current user context if not set
        if self.created_by is None:
            current_user = get_current_user_from_context()
            if current_user is not None:
                # Convert string ID to PydanticObjectId
                self.created_by = PydanticObjectId(current_user.id)
            else:
                # No user in context - this is an error
                hint = "Either set created_by explicitly or ensure the user is authenticated."
                raise InvalidDocumentAttributeException(
                    model_name=self.__class__.__name__,
                    attribute_name="created_by",
                    reason="created_by must be set before document insertion",
                    details={
                        "message": "Attribute is required to set 'owner_id' during insert.",
                        "hint": hint,
                    },
                )

        # Set owner_id to match created_by initially
        self.owner_id = self.created_by

    # ==========================================================================
    # CLASS METHODS - QUERIES
    # ==========================================================================

    @classmethod
    async def find_by_public_id(
        cls,
        public_id: UUID,
        include_deleted: bool = False,
    ) -> Self | None:
        """
        Find a document by its public UUID.

        Parameters
        ----------
        public_id : UUID
            The public identifier to search for.
        include_deleted : bool, optional
            If True, include soft-deleted documents. Default False.

        Returns
        -------
        Self | None
            The document if found, None otherwise.

        Examples
        --------
        >>> article = await Article.find_by_public_id(
        ...     UUID("550e8400-e29b-41d4-a716-446655440000")
        ... )
        >>> if article:
        ...     print(article.title)

        Notes
        -----
        By default, soft-deleted documents are excluded from results.
        Use `include_deleted=True` to include them.
        """
        query: dict = {"public_id": public_id}

        if not include_deleted:
            query["is_active"] = True

        return await cls.find_one(query)

    @classmethod
    async def get_by_public_id(
        cls,
        public_id: UUID,
        include_deleted: bool = False,
    ) -> Self:
        """
        Get a document by its public UUID or raise an exception.

        Parameters
        ----------
        public_id : UUID
            The public identifier to search for.
        include_deleted : bool, optional
            If True, include soft-deleted documents. Default False.

        Returns
        -------
        Self
            The document.

        Raises
        ------
        DocumentNotFoundException
            If no document is found with the given public_id.

        Examples
        --------
        >>> try:
        ...     article = await Article.get_by_public_id(some_uuid)
        ...     print(article.title)
        ... except DocumentNotFoundException:
        ...     print("Article not found")
        """
        document = await cls.find_by_public_id(public_id, include_deleted)

        if document is None:
            raise DocumentNotFoundException(
                model_name=cls.__name__,
                identifier=str(public_id),
            )

        return document

    @classmethod
    async def find_active(cls, *args: Any, **kwargs: Any) -> list[Self]:
        """
        Find all active (non-deleted) documents matching the criteria.

        Parameters
        ----------
        *args : Any
            Positional arguments passed to find().
        **kwargs : Any
            Keyword arguments passed to find().

        Returns
        -------
        list[Self]
            List of active documents matching the criteria.

        Examples
        --------
        >>> articles = await Article.find_active(Article.owner_id == user_id)
        """
        return await cls.find(
            *args,
            cls.is_active == True,  # noqa: E712
            **kwargs,
        ).to_list()

    @classmethod
    async def find_by_owner(
        cls,
        owner_id: PydanticObjectId,
        include_deleted: bool = False,
    ) -> list[Self]:
        """
        Find all documents owned by a specific user.

        Parameters
        ----------
        owner_id : PydanticObjectId
            The owner's ID to filter by.
        include_deleted : bool, optional
            If True, include soft-deleted documents. Default False.

        Returns
        -------
        list[Self]
            List of documents owned by the user.

        Examples
        --------
        >>> my_articles = await Article.find_by_owner(current_user.id)
        """
        query: dict = {"owner_id": owner_id}

        if not include_deleted:
            query["is_active"] = True

        return await cls.find(query).to_list()

    # ==========================================================================
    # INSTANCE METHODS - OWNERSHIP
    # ==========================================================================

    def is_owner(self, user_id: PydanticObjectId) -> bool:
        """
        Check if a user is the current owner of this document.

        This method compares the provided user_id with the document's
        owner_id to determine ownership.

        Parameters
        ----------
        user_id : PydanticObjectId
            The user ID to check ownership against.

        Returns
        -------
        bool
            True if the user is the owner, False otherwise.

        Examples
        --------
        >>> if article.is_owner(current_user.id):
        ...     # User can edit the article
        ...     article.title = "New Title"
        ...     await article.save()
        ... else:
        ...     raise PermissionError("You don't own this article")

        Notes
        -----
        This method only checks current ownership, not original creation.
        Use is_created_by() to check the original creator.
        """
        return self.owner_id == user_id

    def is_created_by(self, user_id: PydanticObjectId) -> bool:
        """
        Check if a user is the original creator of this document.

        This method compares the provided user_id with the document's
        created_by field, which never changes after creation.

        Parameters
        ----------
        user_id : PydanticObjectId
            The user ID to check against.

        Returns
        -------
        bool
            True if the user created the document, False otherwise.

        Examples
        --------
        >>> if article.is_created_by(user.id):
        ...     print("You created this article")

        >>> # Check both creator and owner
        >>> if article.is_created_by(user.id) and not article.is_owner(user.id):
        ...     print("You created this but no longer own it")

        Notes
        -----
        Unlike owner_id, created_by never changes even if ownership is
        transferred. This preserves attribution and audit trails.
        """
        return self.created_by == user_id

    def can_transfer(
        self,
        from_user_id: PydanticObjectId,
        to_user_id: PydanticObjectId | None = None,
    ) -> bool:
        """
        Check if ownership can be transferred from one user to another.

        This method validates whether a transfer is allowed based on:
        1. Whether ownership transfer is enabled for this model
        2. Whether the from_user is the current owner
        3. Optional: Whether the to_user is different from current owner

        Parameters
        ----------
        from_user_id : PydanticObjectId
            ID of the user requesting the transfer (must be current owner).
        to_user_id : PydanticObjectId | None, optional
            ID of the user to transfer ownership to. If provided, ensures
            it's different from the current owner.

        Returns
        -------
        bool
            True if transfer is allowed, False otherwise.

        Examples
        --------
        >>> # Check if current user can transfer
        >>> if article.can_transfer(current_user.id):
        ...     # Show transfer UI
        ...     pass

        >>> # Check if transfer to specific user is allowed
        >>> if article.can_transfer(current_user.id, new_owner.id):
        ...     await article.transfer_to(new_owner.id, current_user.id)

        Notes
        -----
        This method performs validation only. Use transfer_to() to actually
        perform the transfer.
        """
        # Check if ownership transfer is enabled for this model
        if not self._ownership_transfer_enabled:
            return False

        # Verify the from_user is the current owner
        if not self.is_owner(from_user_id):
            return False

        # If to_user is specified, ensure it's different from current owner
        return to_user_id is not None and to_user_id == self.owner_id

    async def transfer_to(
        self,
        new_owner_id: PydanticObjectId,
        transferred_by: PydanticObjectId,
    ) -> None:
        """
        Transfer ownership of this document to a new owner.

        This method changes the owner_id to a new user while preserving
        the created_by field. The transfer is validated before execution.

        Parameters
        ----------
        new_owner_id : PydanticObjectId
            ID of the user who will become the new owner.
        transferred_by : PydanticObjectId
            ID of the user performing the transfer (must be current owner).

        Raises
        ------
        PermissionError
            If ownership transfer is disabled for this model.
        PermissionError
            If transferred_by is not the current owner.
        ValueError
            If new_owner_id is the same as current owner.

        Examples
        --------
        >>> # Transfer ownership to another user
        >>> await article.transfer_to(
        ...     new_owner_id=new_user.id,
        ...     transferred_by=current_user.id,
        ... )
        >>> assert article.owner_id == new_user.id
        >>> assert article.created_by == original_creator.id  # Unchanged

        Notes
        -----
        - This method saves the document after updating owner_id
        - created_by is never modified to preserve attribution
        - Ownership transfer must be enabled (_ownership_transfer_enabled=True)
        - Only the current owner can transfer ownership
        - The updated_at timestamp will be updated automatically
        """
        # Validate transfer is enabled
        if not self._ownership_transfer_enabled:
            raise PermissionError(
                self.__class__.__name__, "Ownership transfer is disabled for this model."
            )

        # Validate transferred_by is the current owner
        if not self.is_owner(transferred_by):
            raise PermissionError(transferred_by, "Only the current owner can transfer ownership.")

        # Validate new owner is different
        if new_owner_id == self.owner_id:
            raise ValueError(new_owner_id, "New owner must be different from current owner.")

        # Perform the transfer
        self.owner_id = new_owner_id

        # Save the document (this will trigger updated_at)
        await self.save()

    def is_owned_by(self, user_id: PydanticObjectId) -> bool:
        """
        Check if the document is owned by a specific user.

        .. deprecated::
            Use :meth:`is_owner` instead.
            This method is kept for backward compatibility.

        Parameters
        ----------
        user_id : PydanticObjectId
            The user ID to check ownership against.

        Returns
        -------
        bool
            True if the user is the owner, False otherwise.

        Examples
        --------
        >>> if article.is_owned_by(current_user.id):
        ...     # User can modify the article
        ...     pass
        """
        return self.is_owner(user_id)

    # ==========================================================================
    # INSTANCE METHODS - SOFT DELETE
    # ==========================================================================

    def is_deleted(self) -> bool:
        """
        Check if the document is soft-deleted.

        Returns
        -------
        bool
            True if the document is soft-deleted, False if active.

        Examples
        --------
        >>> if article.is_deleted():
        ...     print("This article has been deleted")
        """
        return not self.is_active

    async def soft_delete(self, deleted_by: PydanticObjectId) -> None:
        """
        Soft delete the document by marking it as inactive if soft-delete is enabled in the model.

        This method marks the document as deleted without removing it
        from the database. The document can be restored later using
        the `restore()` method.

        Parameters
        ----------
        deleted_by : PydanticObjectId
            ID of the user performing the deletion.

        Raises
        ------
        SoftDeleteNotActivatedException
            If soft delete is not enabled for this model.
        DocumentAlreadyDeletedException
            If the document is already soft-deleted.

        Examples
        --------
        >>> await article.soft_delete(deleted_by=current_user.id)
        >>> assert article.is_deleted()
        >>> assert article.deleted_by == current_user.id

        Notes
        -----
        This method saves the document after modification.
        Use `delete()` for permanent removal from database.
        """
        if not self._soft_delete_enabled:
            raise SoftDeleteNotActivatedException(
                model_name=self.__class__.__name__,
            )

        if self.is_deleted():
            raise DocumentAlreadyDeletedException(
                model_name=self.__class__.__name__,
                identifier=str(self.public_id),
            )

        self.is_active = False
        self.deleted_at = datetime.now(UTC)
        self.deleted_by = deleted_by

        await self.save()

    async def restore(self) -> None:
        """
        Restore a soft-deleted document to active state.

        This method reverses a soft delete operation, making the
        document active and visible again.

        Raises
        ------
        DocumentNotDeletedException
            If the document is not soft-deleted.

        Examples
        --------
        >>> await article.restore()
        >>> assert not article.is_deleted()
        >>> assert article.deleted_at is None

        Notes
        -----
        This method saves the document after modification.
        """
        if not self.is_deleted():
            raise DocumentNotDeletedException(
                model_name=self.__class__.__name__,
                identifier=str(self.public_id),
            )

        self.is_active = True
        self.deleted_at = None
        self.deleted_by = None

        await self.save()

    # ==========================================================================
    # INSTANCE METHODS - SERIALIZATION
    # ==========================================================================

    def to_public_dict(
        self,
        exclude_fields: set[str] | None = None,
    ) -> dict[str, Any]:
        """
        Convert document to a dictionary safe for API responses.

        This method excludes the internal MongoDB ObjectId and any
        specified fields, returning only public-safe data.

        Parameters
        ----------
        exclude_fields : set[str] | None, optional
            Additional field names to exclude from the output.

        Returns
        -------
        dict[str, Any]
            Dictionary representation safe for API responses.

        Examples
        --------
        >>> data = article.to_public_dict()
        >>> assert "id" not in data  # Internal ID excluded
        >>> assert "public_id" in data

        >>> data = article.to_public_dict(exclude_fields={"draft_notes"})
        >>> assert "draft_notes" not in data
        """
        # Always exclude internal MongoDB ID
        base_excludes = {"id"}

        if exclude_fields:
            base_excludes = base_excludes.union(exclude_fields)

        return self.model_dump(
            exclude=base_excludes,
            mode="json",
        )
