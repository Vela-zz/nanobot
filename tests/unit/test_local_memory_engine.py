"""Tests for LocalMemoryEngine implementation."""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch

from nanobot.agent.memory_engines.local import LocalMemoryEngine


class TestLocalMemoryEngine:
    """Test the LocalMemoryEngine implementation."""

    @pytest.fixture
    def temp_workspace(self):
        """Create a temporary workspace directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)

    @pytest.fixture
    def memory_engine(self, temp_workspace):
        """Create a LocalMemoryEngine instance."""
        return LocalMemoryEngine(temp_workspace)

    @pytest.mark.asyncio
    async def test_create_namespace_creates_directory(self, memory_engine, temp_workspace):
        """Creating a namespace should create the corresponding directory."""
        namespace = "test_namespace"

        await memory_engine.create_namespace(namespace)

        expected_dir = temp_workspace / "memory" / namespace
        assert expected_dir.exists()
        assert expected_dir.is_dir()

    @pytest.mark.asyncio
    async def test_create_namespace_idempotent(self, memory_engine, temp_workspace):
        """Creating the same namespace multiple times should be idempotent."""
        namespace = "test_namespace"

        # Create twice
        await memory_engine.create_namespace(namespace)
        await memory_engine.create_namespace(namespace)

        expected_dir = temp_workspace / "memory" / namespace
        assert expected_dir.exists()

    @pytest.mark.asyncio
    async def test_read_long_term_empty_namespace(self, memory_engine):
        """Reading from a non-existent namespace should return empty string."""
        result = await memory_engine.read_long_term("nonexistent")
        assert result == ""

    @pytest.mark.asyncio
    async def test_write_and_read_long_term(self, memory_engine):
        """Writing and reading long-term memory should work correctly."""
        namespace = "test"
        content = "This is test memory content."

        await memory_engine.create_namespace(namespace)
        await memory_engine.write_long_term(content, namespace)

        result = await memory_engine.read_long_term(namespace)
        assert result == content

    @pytest.mark.asyncio
    async def test_append_history(self, memory_engine):
        """Appending to history should work correctly."""
        namespace = "test"
        entry1 = "First history entry"
        entry2 = "Second history entry"

        await memory_engine.create_namespace(namespace)
        await memory_engine.append_history(entry1, namespace)
        await memory_engine.append_history(entry2, namespace)

        history_file = memory_engine._get_memory_dir(namespace) / "HISTORY.md"
        content = history_file.read_text()

        assert entry1 in content
        assert entry2 in content
        assert content.endswith(entry2 + "\n\n")

    @pytest.mark.asyncio
    async def test_get_memory_context_with_content(self, memory_engine):
        """Getting memory context should format content correctly."""
        namespace = "test"
        content = "Test memory content"

        await memory_engine.create_namespace(namespace)
        await memory_engine.write_long_term(content, namespace)

        result = await memory_engine.get_memory_context(namespace)

        assert "## Long-term Memory" in result
        assert content in result

    @pytest.mark.asyncio
    async def test_get_memory_context_empty(self, memory_engine):
        """Getting memory context for empty namespace should return empty."""
        result = await memory_engine.get_memory_context("nonexistent")
        assert result == ""

    @pytest.mark.asyncio
    async def test_default_namespace_main(self, memory_engine):
        """Default namespace should be 'main'."""
        content = "Main memory content"

        await memory_engine.write_long_term(content)

        result = await memory_engine.read_long_term()
        assert result == content

    @pytest.mark.asyncio
    async def test_namespace_isolation(self, memory_engine):
        """Different namespaces should be completely isolated."""
        namespace1 = "ns1"
        namespace2 = "ns2"
        content1 = "Content for namespace 1"
        content2 = "Content for namespace 2"

        await memory_engine.create_namespace(namespace1)
        await memory_engine.create_namespace(namespace2)

        await memory_engine.write_long_term(content1, namespace1)
        await memory_engine.write_long_term(content2, namespace2)

        result1 = await memory_engine.read_long_term(namespace1)
        result2 = await memory_engine.read_long_term(namespace2)

        assert result1 == content1
        assert result2 == content2
        assert result1 != result2

    def test_get_memory_dir(self, memory_engine, temp_workspace):
        """_get_memory_dir should return correct path."""
        namespace = "test"
        expected = temp_workspace / "memory" / namespace
        actual = memory_engine._get_memory_dir(namespace)
        assert actual == expected

    def test_get_memory_file(self, memory_engine, temp_workspace):
        """_get_memory_file should return correct path."""
        namespace = "test"
        expected = temp_workspace / "memory" / namespace / "MEMORY.md"
        actual = memory_engine._get_memory_file(namespace)
        assert actual == expected

    def test_get_history_file(self, memory_engine, temp_workspace):
        """_get_history_file should return correct path."""
        namespace = "test"
        expected = temp_workspace / "memory" / namespace / "HISTORY.md"
        actual = memory_engine._get_history_file(namespace)
        assert actual == expected

    def test_handles_local_consolidation_flag(self, memory_engine):
        """LocalMemoryEngine should indicate local consolidation support."""
        assert memory_engine.handles_local_consolidation is True
