"""Mem0-based memory engine implementation."""

from typing import Dict, Any
from mem0 import Memory

from nanobot.agent.memory_engines.base import MemoryEngine
from nanobot.config.schema import Mem0Config


class Mem0MemoryEngine(MemoryEngine):
    """Mem0-based memory storage engine with namespace isolation.

    This engine integrates with the mem0 library for advanced memory management
    including vector storage, semantic search, and automatic memory consolidation.
    Each namespace corresponds to a separate mem0 user.
    """

    def __init__(self, config: Mem0Config):
        """Initialize the mem0 memory engine.

        Args:
            config: Mem0 configuration containing API key, base URL, etc.
        """
        self.config = config
        self._memories: Dict[str, Memory] = {}

    def _get_memory(self, namespace: str) -> Memory:
        """Get or create a Memory instance for the namespace."""
        if namespace not in self._memories:
            self._memories[namespace] = Memory(
                api_key=self.config.api_key,
                base_url=self.config.base_url,
                user_id=namespace,
                model=self.config.model
            )
        return self._memories[namespace]

    async def create_namespace(self, namespace: str) -> None:
        """Create a new isolated memory namespace.

        Args:
            namespace: The namespace to create
        """
        # Just ensure the memory instance is created
        self._get_memory(namespace)

    async def read_long_term(self, namespace: str = "main") -> str:
        """Read long-term memory content for the specified namespace.

        Args:
            namespace: The memory namespace to read from

        Returns:
            The long-term memory content as a string
        """
        memory = self._get_memory(namespace)
        memories = memory.get_all()
        if not memories:
            return ""

        # Combine all memory entries into a single string
        contents = []
        for mem in memories:
            if isinstance(mem, dict) and 'content' in mem:
                contents.append(mem['content'])
            elif isinstance(mem, str):
                contents.append(mem)

        return "\n\n".join(contents)

    async def write_long_term(self, content: str, namespace: str = "main") -> None:
        """Write long-term memory content for the specified namespace.

        Args:
            content: The memory content to write
            namespace: The memory namespace to write to
        """
        memory = self._get_memory(namespace)
        memory.add(content, user_id=namespace)

    async def append_history(self, entry: str, namespace: str = "main") -> None:
        """Append an entry to the history log for the specified namespace.

        Args:
            entry: The history entry to append
            namespace: The memory namespace to append to
        """
        memory = self._get_memory(namespace)
        memory.add(entry, user_id=namespace)

    async def get_memory_context(self, namespace: str = "main") -> str:
        """Get formatted memory context for inclusion in prompts.

        Args:
            namespace: The memory namespace to get context for

        Returns:
            Formatted memory context string suitable for prompts
        """
        long_term = await self.read_long_term(namespace)
        if long_term:
            return f"## Long-term Memory\n{long_term}"
        return ""

    @property
    def handles_local_consolidation(self) -> bool:
        """Mem0 engine does not use local consolidation logic."""
        return False