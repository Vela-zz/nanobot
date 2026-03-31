"""Abstract base class for memory engines."""

from abc import ABC, abstractmethod
from typing import Protocol


class MemoryEngine(ABC):
    """Abstract base class for memory storage engines.

    This interface defines the contract that all memory engines must implement
    to provide persistent storage for agent memory with namespace isolation.
    """

    @abstractmethod
    async def read_long_term(self, namespace: str = "main") -> str:
        """Read long-term memory content for the specified namespace.

        Args:
            namespace: The memory namespace to read from

        Returns:
            The long-term memory content as a string
        """
        raise NotImplementedError

    @abstractmethod
    async def write_long_term(self, content: str, namespace: str = "main") -> None:
        """Write long-term memory content for the specified namespace.

        Args:
            content: The memory content to write
            namespace: The memory namespace to write to
        """
        raise NotImplementedError

    @abstractmethod
    async def append_history(self, entry: str, namespace: str = "main") -> None:
        """Append an entry to the history log for the specified namespace.

        Args:
            entry: The history entry to append
            namespace: The memory namespace to append to
        """
        raise NotImplementedError

    @abstractmethod
    async def get_memory_context(self, namespace: str = "main") -> str:
        """Get formatted memory context for inclusion in prompts.

        Args:
            namespace: The memory namespace to get context for

        Returns:
            Formatted memory context string suitable for prompts
        """
        raise NotImplementedError

    @abstractmethod
    async def create_namespace(self, namespace: str) -> None:
        """Create a new isolated memory namespace.

        Args:
            namespace: The namespace to create

        Note:
            This should be idempotent - creating an existing namespace
            should not raise an error.
        """
        raise NotImplementedError

    @property
    def handles_local_consolidation(self) -> bool:
        """Whether this engine uses local, file-based consolidation logic."""
        return False
