"""Tests for memory engine factory."""

import pytest
from pathlib import Path

from nanobot.agent.memory_engines.factory import create_memory_engine
from nanobot.agent.memory_engines.local import LocalMemoryEngine
from nanobot.agent.memory_engines.mem0 import Mem0MemoryEngine
from nanobot.config.schema import MemoryConfig, Mem0Config


class TestMemoryEngineFactory:
    """Test the memory engine factory function."""

    def test_create_local_engine(self, tmp_path):
        """Creating a local engine should return LocalMemoryEngine instance."""
        config = MemoryConfig(engine="local")

        engine = create_memory_engine(config, tmp_path)

        assert isinstance(engine, LocalMemoryEngine)

    def test_create_mem0_engine(self, tmp_path):
        """Creating a mem0 engine should return Mem0MemoryEngine instance."""
        mem0_config = Mem0Config(api_key="test_key", base_url="https://api.mem0.ai", model="text-embedding-ada-002")
        config = MemoryConfig(engine="mem0", parameters=mem0_config)

        engine = create_memory_engine(config, tmp_path)

        assert isinstance(engine, Mem0MemoryEngine)
        assert engine.config == mem0_config

    def test_create_unknown_engine_raises_error(self, tmp_path):
        """Creating an unknown engine type should raise ValueError."""
        config = MemoryConfig(engine="unknown")

        with pytest.raises(ValueError, match="Unknown memory engine type: unknown"):
            create_memory_engine(config, tmp_path)

    def test_factory_uses_workspace(self, tmp_path):
        """Factory should pass workspace to engine constructor."""
        config = MemoryConfig(engine="local")

        engine = create_memory_engine(config, tmp_path)

        # Test that the engine uses the correct workspace
        assert engine.workspace == tmp_path
