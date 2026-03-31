"""Local file-based memory engine implementation."""

import asyncio
import contextlib
import fcntl
from pathlib import Path
from typing import Dict

from nanobot.agent.memory_engines.base import MemoryEngine
from nanobot.utils.helpers import ensure_dir


class LocalMemoryEngine(MemoryEngine):
    """File-based memory storage engine with namespace isolation.

    This engine stores memory in the local filesystem using the same
    two-layer approach as the original system (MEMORY.md + HISTORY.md)
    but with namespace-based directory isolation.
    """

    def __init__(self, workspace: Path):
        """Initialize the local memory engine.

        Args:
            workspace: The workspace directory for storing memory files
        """
        self.workspace = workspace
        self._memory_dirs: Dict[str, Path] = {}

    def _get_memory_dir(self, namespace: str) -> Path:
        """Get the memory directory for a namespace."""
        if namespace not in self._memory_dirs:
            self._memory_dirs[namespace] = ensure_dir(
                self.workspace / "memory" / namespace
            )
        return self._memory_dirs[namespace]

    def _get_memory_file(self, namespace: str) -> Path:
        """Get the MEMORY.md file path for a namespace."""
        return self._get_memory_dir(namespace) / "MEMORY.md"

    def _get_history_file(self, namespace: str) -> Path:
        """Get the HISTORY.md file path for a namespace."""
        return self._get_memory_dir(namespace) / "HISTORY.md"

    def _get_lock_file(self, namespace: str) -> Path:
        """Get the lock file path for a namespace."""
        return self._get_memory_dir(namespace) / ".lock"

    @contextlib.contextmanager
    def _namespace_lock(self, namespace: str):
        """Acquire an inter-process lock for a namespace.
        
        This lock guards all read/write operations within a namespace,
        ensuring atomic read-modify-write semantics across MEMORY.md
        and HISTORY.md files.
        """
        lock_file = self._get_lock_file(namespace)
        ensure_dir(lock_file.parent)
        with open(lock_file, "a+", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def _read_long_term_sync(self, namespace: str = "main") -> str:
        """Synchronously read long-term memory with namespace lock."""
        memory_file = self._get_memory_file(namespace)
        with self._namespace_lock(namespace):
            if memory_file.exists():
                return memory_file.read_text(encoding="utf-8")
            return ""

    def _write_long_term_sync(self, content: str, namespace: str = "main") -> None:
        """Synchronously write long-term memory with namespace lock."""
        memory_file = self._get_memory_file(namespace)
        with self._namespace_lock(namespace):
            memory_file.write_text(content, encoding="utf-8")

    def _append_history_sync(self, entry: str, namespace: str = "main") -> None:
        """Synchronously append history with namespace lock."""
        history_file = self._get_history_file(namespace)
        with self._namespace_lock(namespace):
            self._append_to_file(history_file, entry)

    async def create_namespace(self, namespace: str) -> None:
        """Create a new isolated memory namespace.

        Args:
            namespace: The namespace to create
        """
        await asyncio.to_thread(self._get_memory_dir, namespace)

    async def read_long_term(self, namespace: str = "main") -> str:
        """Read long-term memory content for the specified namespace.

        Args:
            namespace: The memory namespace to read from

        Returns:
            The long-term memory content as a string
        """
        return await asyncio.to_thread(self._read_long_term_sync, namespace)

    async def write_long_term(self, content: str, namespace: str = "main") -> None:
        """Write long-term memory content for the specified namespace.

        Args:
            content: The memory content to write
            namespace: The memory namespace to write to
        """
        await asyncio.to_thread(self._write_long_term_sync, content, namespace)

    async def append_history(self, entry: str, namespace: str = "main") -> None:
        """Append an entry to the history log for the specified namespace.

        Args:
            entry: The history entry to append
            namespace: The memory namespace to append to
        """
        await asyncio.to_thread(self._append_history_sync, entry, namespace)

    def _append_to_file(self, file_path: Path, content: str) -> None:
        """Synchronously append content to a file."""
        with open(file_path, "a", encoding="utf-8") as f:
            f.write(content.rstrip() + "\n\n")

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
        """Local backend supports the built-in local consolidation flow."""
        return True
