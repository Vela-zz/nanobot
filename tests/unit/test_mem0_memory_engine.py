"""Tests for Mem0MemoryEngine implementation."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from nanobot.agent.memory_engines.mem0 import Mem0MemoryEngine
from nanobot.config.schema import Mem0Config


class TestMem0MemoryEngine:
    """Test the Mem0MemoryEngine implementation."""

    @pytest.fixture
    def mem0_config(self):
        """Create a Mem0Config instance."""
        return Mem0Config(
            api_key="test_api_key",
            base_url="https://api.mem0.ai",
            model="text-embedding-ada-002"
        )

    @pytest.fixture
    def memory_engine(self, mem0_config):
        """Create a Mem0MemoryEngine instance."""
        return Mem0MemoryEngine(mem0_config)

    @pytest.mark.asyncio
    async def test_create_namespace_creates_user(self, memory_engine):
        """Creating a namespace should initialize mem0 user."""
        namespace = "test_namespace"

        with patch('nanobot.agent.memory_engines.mem0.Memory') as mock_memory_class:
            mock_memory = MagicMock()
            mock_memory_class.return_value = mock_memory

            await memory_engine.create_namespace(namespace)

            # Should create Memory instance with user_id
            mock_memory_class.assert_called_once_with(
                api_key=memory_engine.config.api_key,
                base_url=memory_engine.config.base_url,
                user_id=namespace,
                model=memory_engine.config.model
            )

    @pytest.mark.asyncio
    async def test_read_long_term_empty_namespace(self, memory_engine):
        """Reading from a non-existent namespace should return empty string."""
        namespace = "nonexistent"

        with patch('nanobot.agent.memory_engines.mem0.Memory') as mock_memory_class:
            mock_memory = MagicMock()
            mock_memory.get_all.return_value = []
            mock_memory_class.return_value = mock_memory

            result = await memory_engine.read_long_term(namespace)

            assert result == ""
            mock_memory.get_all.assert_called_once()

    @pytest.mark.asyncio
    async def test_write_and_read_long_term(self, memory_engine):
        """Writing and reading long-term memory should work correctly."""
        namespace = "test"
        content = "This is test memory content."

        with patch('nanobot.agent.memory_engines.mem0.Memory') as mock_memory_class:
            mock_memory = MagicMock()
            mock_memory_class.return_value = mock_memory

            # Mock get_all to return the written content
            mock_memory.get_all.return_value = [{"content": content}]

            await memory_engine.write_long_term(content, namespace)
            result = await memory_engine.read_long_term(namespace)

            assert result == content
            mock_memory.add.assert_called_once_with(content, user_id=namespace)

    @pytest.mark.asyncio
    async def test_append_history(self, memory_engine):
        """Appending to history should add to mem0 memory."""
        namespace = "test"
        entry = "History entry"

        with patch('nanobot.agent.memory_engines.mem0.Memory') as mock_memory_class:
            mock_memory = MagicMock()
            mock_memory_class.return_value = mock_memory

            await memory_engine.append_history(entry, namespace)

            mock_memory.add.assert_called_once_with(entry, user_id=namespace)

    @pytest.mark.asyncio
    async def test_get_memory_context_with_content(self, memory_engine):
        """Getting memory context should format content correctly."""
        namespace = "test"
        content = "Test memory content"

        with patch('nanobot.agent.memory_engines.mem0.Memory') as mock_memory_class:
            mock_memory = MagicMock()
            mock_memory.get_all.return_value = [{"content": content}]
            mock_memory_class.return_value = mock_memory

            result = await memory_engine.get_memory_context(namespace)

            assert "## Long-term Memory" in result
            assert content in result

    @pytest.mark.asyncio
    async def test_get_memory_context_empty(self, memory_engine):
        """Getting memory context for empty namespace should return empty."""
        namespace = "empty"

        with patch('nanobot.agent.memory_engines.mem0.Memory') as mock_memory_class:
            mock_memory = MagicMock()
            mock_memory.get_all.return_value = []
            mock_memory_class.return_value = mock_memory

            result = await memory_engine.get_memory_context(namespace)

            assert result == ""

    @pytest.mark.asyncio
    async def test_default_namespace_main(self, memory_engine):
        """Default namespace should be 'main'."""
        content = "Main memory content"

        with patch('nanobot.agent.memory_engines.mem0.Memory') as mock_memory_class:
            mock_memory = MagicMock()
            mock_memory.get_all.return_value = [{"content": content}]
            mock_memory_class.return_value = mock_memory

            result = await memory_engine.read_long_term()

            assert result == content
            mock_memory.get_all.assert_called_once()

    @pytest.mark.asyncio
    async def test_namespace_isolation(self, memory_engine):
        """Different namespaces should be completely isolated."""
        namespace1 = "ns1"
        namespace2 = "ns2"
        content1 = "Content for namespace 1"
        content2 = "Content for namespace 2"

        with patch('nanobot.agent.memory_engines.mem0.Memory') as mock_memory_class:
            mock_memory1 = MagicMock()
            mock_memory2 = MagicMock()
            mock_memory1.get_all.return_value = [{"content": content1}]
            mock_memory2.get_all.return_value = [{"content": content2}]

            def mock_init(*args, **kwargs):
                user_id = kwargs.get('user_id')
                if user_id == namespace1:
                    return mock_memory1
                elif user_id == namespace2:
                    return mock_memory2
                return MagicMock()

            mock_memory_class.side_effect = mock_init

            await memory_engine.create_namespace(namespace1)
            await memory_engine.create_namespace(namespace2)

            await memory_engine.write_long_term(content1, namespace1)
            await memory_engine.write_long_term(content2, namespace2)

            result1 = await memory_engine.read_long_term(namespace1)
            result2 = await memory_engine.read_long_term(namespace2)

            assert result1 == content1
            assert result2 == content2
            assert result1 != result2

    def test_handles_local_consolidation_flag(self, memory_engine):
        """Mem0MemoryEngine should not handle local consolidation."""
        assert memory_engine.handles_local_consolidation is False
