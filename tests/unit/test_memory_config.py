"""Tests for memory configuration schema."""

import pytest
from pathlib import Path

from nanobot.config.schema import Config, MemoryConfig, Mem0Config


class TestMemoryConfig:
    """Test memory configuration classes."""

    def test_memory_config_defaults(self):
        """MemoryConfig should have correct defaults."""
        config = MemoryConfig()

        assert config.engine == "local"
        assert config.namespace == ""
        assert config.subagents_enabled is True

    def test_mem0_config_defaults(self):
        """Mem0Config should have correct defaults."""
        config = Mem0Config()

        assert config.api_key == ""
        assert config.base_url == ""

    def test_config_has_memory_defaults(self):
        """Config should include memory configuration in agent defaults."""
        config = Config()

        assert hasattr(config.agents.defaults, 'memory')
        assert isinstance(config.agents.defaults.memory, MemoryConfig)
        assert config.agents.defaults.memory.engine == "local"


class TestMemoryNamespaceResolution:
    """Test memory namespace resolution logic."""

    def test_get_memory_namespace_explicit(self):
        """Should return explicit namespace when set."""
        config = Config()
        config.agents.defaults.memory.namespace = "explicit_namespace"

        result = config.get_memory_namespace()

        assert result == "explicit_namespace"

    def test_get_memory_namespace_auto_from_nanobot_prefix(self):
        """Should auto-generate namespace from nanobot-prefixed config path."""
        config = Config()
        config._config_path = "/home/user/.nanobot-telegram/config.json"

        result = config.get_memory_namespace()

        assert result == "telegram"

    def test_get_memory_namespace_auto_from_path(self):
        """Should auto-generate namespace from config filename."""
        config = Config()
        config._config_path = "/path/to/myconfig.json"

        result = config.get_memory_namespace()

        assert result == "myconfig"

    def test_get_memory_namespace_default_fallback(self):
        """Should return 'default' when no path is available."""
        config = Config()
        # No _config_path set

        result = config.get_memory_namespace()

        assert result == "default"

    @pytest.mark.parametrize("config_path,expected", [
        ("/home/user/.nanobot-discord/config.json", "discord"),
        ("/etc/nanobot-slack/config.json", "slack"),
        ("/path/to/custom-config.json", "custom-config"),
        ("config.json", "config"),
    ])
    def test_get_memory_namespace_various_paths(self, config_path, expected):
        """Should correctly parse namespace from various config paths."""
        config = Config()
        config._config_path = config_path

        result = config.get_memory_namespace()

        assert result == expected
