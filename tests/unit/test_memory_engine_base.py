"""Tests for memory engine base class and interface."""

import pytest
from abc import ABC
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from nanobot.agent.memory_engines.base import MemoryEngine


class TestMemoryEngine:
    """Test the abstract MemoryEngine base class."""

    def test_memory_engine_is_abstract(self):
        """MemoryEngine should be an abstract base class."""
        assert issubclass(MemoryEngine, ABC)

        # Should not be able to instantiate directly
        with pytest.raises(TypeError):
            MemoryEngine()

    def test_memory_engine_has_abstract_methods(self):
        """MemoryEngine should define the required abstract methods."""
        expected_methods = [
            "read_long_term",
            "write_long_term",
            "append_history",
            "get_memory_context",
            "create_namespace",
        ]

        for method_name in expected_methods:
            assert hasattr(MemoryEngine, method_name)
            method = getattr(MemoryEngine, method_name)
            assert hasattr(method, "__isabstractmethod__")
            assert method.__isabstractmethod__

    def test_abstract_methods_raise_not_implemented(self):
        """Abstract methods should raise NotImplementedError."""
        # Create a minimal concrete implementation for testing
        class TestEngine(MemoryEngine):
            def read_long_term(self, namespace: str = "main") -> str:
                raise NotImplementedError

            def write_long_term(self, content: str, namespace: str = "main") -> None:
                raise NotImplementedError

            def append_history(self, entry: str, namespace: str = "main") -> None:
                raise NotImplementedError

            def get_memory_context(self, namespace: str = "main") -> str:
                raise NotImplementedError

            def create_namespace(self, namespace: str) -> None:
                raise NotImplementedError

        engine = TestEngine()

        with pytest.raises(NotImplementedError):
            engine.read_long_term()

        with pytest.raises(NotImplementedError):
            engine.write_long_term("test")

        with pytest.raises(NotImplementedError):
            engine.append_history("test")

        with pytest.raises(NotImplementedError):
            engine.get_memory_context()

        with pytest.raises(NotImplementedError):
            engine.create_namespace("test")

    def test_default_namespace_parameter(self):
        """Methods should default to 'main' namespace."""
        class TestEngine(MemoryEngine):
            def read_long_term(self, namespace: str = "main") -> str:
                return f"namespace:{namespace}"

            def write_long_term(self, content: str, namespace: str = "main") -> None:
                pass

            def append_history(self, entry: str, namespace: str = "main") -> None:
                pass

            def get_memory_context(self, namespace: str = "main") -> str:
                return f"context:{namespace}"

            def create_namespace(self, namespace: str) -> None:
                pass

        engine = TestEngine()

        # Test default namespace
        assert engine.read_long_term() == "namespace:main"
        assert engine.get_memory_context() == "context:main"

        # Test explicit namespace
        assert engine.read_long_term("custom") == "namespace:custom"
        assert engine.get_memory_context("custom") == "context:custom"

    def test_default_handles_local_consolidation(self):
        class TestEngine(MemoryEngine):
            def read_long_term(self, namespace: str = "main") -> str:
                return ""

            def write_long_term(self, content: str, namespace: str = "main") -> None:
                pass

            def append_history(self, entry: str, namespace: str = "main") -> None:
                pass

            def get_memory_context(self, namespace: str = "main") -> str:
                return ""

            def create_namespace(self, namespace: str) -> None:
                pass

        engine = TestEngine()
        assert engine.handles_local_consolidation is False
