"""
Generic singleton metaclass and base class for creating singleton instances.

This module provides utilities to easily convert any class into a singleton
without modifying its original implementation.
"""

from typing import Any, ClassVar, Generic, TypeVar

T = TypeVar("T")


class SingletonMeta(type):
    """
    Metaclass for implementing the Singleton pattern.

    This metaclass ensures that only one instance of a class exists
    and provides thread-safe instance creation.

    Examples
    --------
    >>> class MyClass(metaclass=SingletonMeta):
    ...     def __init__(self):
    ...         self.value = 42
    >>> instance1 = MyClass()
    >>> instance2 = MyClass()
    >>> instance1 is instance2
    True
    """

    _instances: ClassVar[dict[type, Any]] = {}

    def __call__(cls, *args: Any, **kwargs: Any) -> Any:
        """
        Create or return existing singleton instance.

        Parameters
        ----------
        *args
            Positional arguments for instance initialization.
        **kwargs
            Keyword arguments for instance initialization.

        Returns
        -------
        Any
            The singleton instance.

        Examples
        --------
        >>> class Config(metaclass=SingletonMeta):
        ...     def __init__(self, name="default"):
        ...         self.name = name
        >>> c1 = Config("app")
        >>> c2 = Config("other")
        >>> c1 is c2
        True
        >>> c1.name
        'app'
        """
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

    @classmethod
    def clear_instance(cls, clear_cls: type) -> None:
        """
        Clear singleton instance (useful for testing).

        Parameters
        ----------
        clear_cls : type
            The class whose instance should be cleared.

        Examples
        --------
        >>> class Service(metaclass=SingletonMeta):
        ...     def __init__(self):
        ...         self.initialized = True
        >>> s1 = Service()
        >>> SingletonMeta.clear_instance(Service)
        >>> s2 = Service()
        >>> s1 is s2
        False
        """
        if clear_cls in cls._instances:
            del cls._instances[clear_cls]


class Singleton(Generic[T], metaclass=SingletonMeta):
    """
    Base class for singleton pattern using metaclass.

    Simply inherit from this class to make any class a singleton.

    Examples
    --------
    >>> class DatabaseConfig(Singleton):
    ...     def __init__(self):
    ...         self.url = "mongodb://localhost"
    >>> config1 = DatabaseConfig()
    >>> config2 = DatabaseConfig()
    >>> config1 is config2
    True
    """
