"""Factory functions for creating memory engines."""

from pathlib import Path

from nanobot.agent.memory_engines.base import MemoryEngine
from nanobot.agent.memory_engines.local import LocalMemoryEngine
from nanobot.agent.memory_engines.mem0 import Mem0MemoryEngine
from nanobot.config.schema import MemoryConfig


def create_memory_engine(config: MemoryConfig, workspace: Path) -> MemoryEngine:
    """Create a memory engine instance.

    Args:
        config: The memory configuration
        workspace: The workspace directory for the engine

    Returns:
        A configured memory engine instance

    Raises:
        ValueError: If the engine type is unknown
    """
    if config.engine == "local":
        return LocalMemoryEngine(workspace)
    elif config.engine == "mem0":
        return Mem0MemoryEngine(config.parameters)
    else:
        raise ValueError(f"Unknown memory engine type: {config.engine}")
