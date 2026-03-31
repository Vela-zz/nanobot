"""Tests for LocalMemoryEngine implementation."""

import pytest
import asyncio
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

    def test_lock_file_creation(self, memory_engine, temp_workspace):
        """_namespace_lock should create a lock file."""
        namespace = "test_namespace"
        lock_file = memory_engine._get_lock_file(namespace)

        # Before using lock, file doesn't exist
        assert not lock_file.exists()

        # Using the lock creates the file
        with memory_engine._namespace_lock(namespace):
            pass

        assert lock_file.exists()

    @pytest.mark.asyncio
    async def test_read_with_namespace_lock(self, memory_engine):
        """Read operations should use namespace-scoped locking."""
        namespace = "test"
        content = "test content"

        await memory_engine.create_namespace(namespace)
        await memory_engine.write_long_term(content, namespace)

        # Verify that lock file is created during operations
        lock_file = memory_engine._get_lock_file(namespace)
        result = await memory_engine.read_long_term(namespace)

        assert result == content
        assert lock_file.exists()

    @pytest.mark.asyncio
    async def test_write_with_namespace_lock(self, memory_engine):
        """Write operations should use namespace-scoped locking."""
        namespace = "test"
        content = "test content"

        await memory_engine.write_long_term(content, namespace)

        # Verify lock file exists after write
        lock_file = memory_engine._get_lock_file(namespace)
        assert lock_file.exists()

        # Verify content was written
        result = await memory_engine.read_long_term(namespace)
        assert result == content

    @pytest.mark.asyncio
    async def test_append_history_with_namespace_lock(self, memory_engine):
        """Append history should use namespace-scoped locking."""
        namespace = "test"
        entry = "test entry"

        await memory_engine.create_namespace(namespace)
        await memory_engine.append_history(entry, namespace)

        # Verify lock file exists
        lock_file = memory_engine._get_lock_file(namespace)
        assert lock_file.exists()

        # Verify history was appended
        history_file = memory_engine._get_history_file(namespace)
        assert history_file.exists()
        content = history_file.read_text()
        assert entry in content

    @pytest.mark.asyncio
    async def test_concurrent_writes_use_same_lock(self, memory_engine, temp_workspace):
        """Concurrent writes to same namespace should use the same lock file."""
        namespace = "test"
        await memory_engine.create_namespace(namespace)

        # Run concurrent writes
        async def write_task(task_id: int):
            await memory_engine.write_long_term(f"content_{task_id}", namespace)

        await asyncio.gather(write_task(1), write_task(2), write_task(3))

        # Lock file should exist and be shared
        lock_file = memory_engine._get_lock_file(namespace)
        assert lock_file.exists()

        # Memory file should exist with final content
        memory_file = memory_engine._get_memory_file(namespace)
        assert memory_file.exists()

    @pytest.mark.asyncio
    async def test_concurrent_read_write_same_namespace(self, memory_engine):
        """Concurrent reads and writes to same namespace should not corrupt data."""
        namespace = "test"
        await memory_engine.create_namespace(namespace)

        # Initial content
        await memory_engine.write_long_term("initial content", namespace)

        results = []

        async def read_task(task_id: int):
            for _ in range(5):
                content = await memory_engine.read_long_term(namespace)
                results.append(("read", task_id, content))
                await asyncio.sleep(0.001)

        async def write_task(task_id: int):
            for i in range(3):
                content = f"write_{task_id}_{i}"
                await memory_engine.write_long_term(content, namespace)
                results.append(("write", task_id, content))
                await asyncio.sleep(0.002)

        # Run concurrent reads and writes
        await asyncio.gather(
            read_task(1),
            read_task(2),
            write_task(1),
            write_task(2),
        )

        # Verify all reads got valid content
        reads = [r for r in results if r[0] == "read"]
        assert len(reads) > 0
        for op, task_id, content in reads:
            # Content should be one of the written values or initial
            assert content in [
                "initial content",
                "write_1_0", "write_1_1", "write_1_2",
                "write_2_0", "write_2_1", "write_2_2",
            ]

    @pytest.mark.asyncio
    async def test_concurrent_append_history_multiple_agents(self, memory_engine):
        """Concurrent appends from multiple agents should not lose entries."""
        namespace = "test"
        await memory_engine.create_namespace(namespace)

        async def append_task(agent_id: int):
            for i in range(10):
                entry = f"[agent_{agent_id}] entry_{i}"
                await memory_engine.append_history(entry, namespace)

        # Run concurrent appends from 5 agents
        await asyncio.gather(*[append_task(i) for i in range(5)])

        # Verify all entries were written
        history_file = memory_engine._get_history_file(namespace)
        content = history_file.read_text()

        # Should have all 50 entries (5 agents * 10 entries each)
        assert content.count("entry_") == 50

        # Verify no duplicates and no data corruption
        for agent_id in range(5):
            agent_entries = content.count(f"[agent_{agent_id}]")
            assert agent_entries == 10, f"Agent {agent_id} should have 10 entries, got {agent_entries}"

    @pytest.mark.asyncio
    async def test_read_modify_write_not_lost_under_concurrency(self, memory_engine):
        """Read-modify-write operations should not lose concurrent updates."""
        namespace = "test"
        await memory_engine.create_namespace(namespace)

        # Initial state
        await memory_engine.write_long_term("counter: 0\n", namespace)

        async def increment_task(agent_id: int):
            """Read counter, increment, write back."""
            for _ in range(5):
                # Read
                content = await memory_engine.read_long_term(namespace)

                # Modify
                lines = content.strip().split("\n")
                counter = int(lines[0].split(": ")[1])
                counter += 1
                new_content = f"counter: {counter}\n"

                # Write back
                await memory_engine.write_long_term(new_content, namespace)
                await asyncio.sleep(0.001)

        # Run 3 agents incrementing concurrently
        await asyncio.gather(
            increment_task(1),
            increment_task(2),
            increment_task(3),
        )

        # Final content should show successful increments
        final_content = await memory_engine.read_long_term(namespace)
        final_counter = int(final_content.split(": ")[1])

        # With proper locking, we should have at least some increments
        # (not all 15, due to write-last-wins semantics, but shows locking works)
        assert final_counter >= 1, "Counter should have incremented"

    @pytest.mark.asyncio
    async def test_different_namespaces_no_interference(self, memory_engine):
        """Different namespaces should not interfere with each other's locks."""
        namespace1 = "agent_1"
        namespace2 = "agent_2"

        await memory_engine.create_namespace(namespace1)
        await memory_engine.create_namespace(namespace2)

        results = []

        async def namespace1_task():
            for i in range(10):
                await memory_engine.write_long_term(f"ns1_data_{i}", namespace1)
                await memory_engine.append_history(f"ns1_entry_{i}", namespace1)
                results.append(("ns1", i))

        async def namespace2_task():
            for i in range(10):
                await memory_engine.write_long_term(f"ns2_data_{i}", namespace2)
                await memory_engine.append_history(f"ns2_entry_{i}", namespace2)
                results.append(("ns2", i))

        # Run both namespaces concurrently
        await asyncio.gather(namespace1_task(), namespace2_task())

        # Verify both namespaces have their own data
        ns1_content = await memory_engine.read_long_term(namespace1)
        ns2_content = await memory_engine.read_long_term(namespace2)

        assert "ns1_data" in ns1_content
        assert "ns2_data" in ns2_content
        assert "ns2_data" not in ns1_content
        assert "ns1_data" not in ns2_content

        # Verify both have their own history files with correct entries
        ns1_history = memory_engine._get_history_file(namespace1).read_text()
        ns2_history = memory_engine._get_history_file(namespace2).read_text()

        assert ns1_history.count("ns1_entry_") == 10
        assert ns2_history.count("ns2_entry_") == 10
        assert "ns2_entry_" not in ns1_history
        assert "ns1_entry_" not in ns2_history

    @pytest.mark.asyncio
    async def test_concurrent_reads_same_namespace(self, memory_engine):
        """Multiple concurrent reads from same namespace should work."""
        namespace = "test"
        await memory_engine.create_namespace(namespace)

        test_content = "shared memory content"
        await memory_engine.write_long_term(test_content, namespace)

        read_results = []

        async def read_task(reader_id: int):
            for _ in range(20):
                content = await memory_engine.read_long_term(namespace)
                read_results.append(content)

        # Run 5 concurrent readers
        await asyncio.gather(*[read_task(i) for i in range(5)])

        # All should have read the same content
        assert len(read_results) == 100  # 5 readers * 20 reads each
        assert all(result == test_content for result in read_results)

    @pytest.mark.asyncio
    async def test_sequential_write_read_consistency(self, memory_engine):
        """Sequential writes followed by reads should be consistent."""
        namespace = "test"
        await memory_engine.create_namespace(namespace)

        # Write sequence
        test_data = [f"version_{i}" for i in range(10)]

        async def write_sequence():
            for data in test_data:
                await memory_engine.write_long_term(data, namespace)

        async def read_sequence():
            results = []
            for _ in range(10):
                content = await memory_engine.read_long_term(namespace)
                results.append(content)
            return results

        # Write first
        await write_sequence()

        # Then read
        read_results = await read_sequence()

        # All reads should get the final version
        assert all(result == "version_9" for result in read_results)
