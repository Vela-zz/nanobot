# Memory Middle Layer Design Document

## Executive Summary

This document outlines the design and implementation of a configurable memory middle layer for the nanobot multiagent system. The system will support multiple memory engines (local file-based, mem0, and future engines) with complete isolation between agent instances and subagents.

**Key Objectives:**
- Enable pluggable memory engines
- Ensure complete memory isolation between agent instances
- Maintain backward compatibility
- Support subagent memory independence
- Provide clean abstraction for future memory technologies

## Requirements

### Functional Requirements

#### FR-1: Memory Engine Abstraction
- **Description**: Provide a unified interface for different memory storage backends
- **Acceptance Criteria**:
  - Support local file-based storage (current system)
  - Support mem0 library integration
  - Extensible for future memory engines
  - Namespace-based isolation

#### FR-2: Instance-Level Memory Isolation
- **Description**: Each agent instance (Telegram, Discord, etc.) must have independent memory
- **Acceptance Criteria**:
  - Configurable memory namespace per instance
  - Auto-generated namespaces from config file paths
  - No memory sharing between instances by default

#### FR-3: Subagent Memory Independence
- **Description**: Subagents must have isolated memory from their parent agent
- **Acceptance Criteria**:
  - Each subagent gets unique namespace within instance
  - Subagent memory persistence across task completion
  - Optional memory inheritance from parent agent

#### FR-4: Backward Compatibility
- **Description**: Existing installations must continue working unchanged
- **Acceptance Criteria**:
  - Default to local engine with auto-generated namespaces
  - No breaking changes to existing APIs
  - Graceful degradation if new features fail

#### FR-5: Configuration Management
- **Description**: Memory behavior must be configurable
- **Acceptance Criteria**:
  - Memory engine selection
  - Namespace configuration
  - Engine-specific settings
  - Validation of configuration

### Non-Functional Requirements

#### NFR-1: Performance
- Memory operations should not significantly impact agent response times
- Support for high-frequency memory operations
- Efficient namespace resolution

#### NFR-2: Reliability
- Memory operations should be atomic where possible
- Graceful handling of memory engine failures
- Data consistency across engine switches

#### NFR-3: Maintainability
- Clean separation of concerns
- Comprehensive test coverage
- Clear documentation and examples

## Architecture Design

### System Context

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Agent Loop    │────│ Memory Middle    │────│ Memory Engines  │
│   (Telegram)    │    │    Layer         │    │ (Local, Mem0)   │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                        │
         └────────────────────────┘
              Instance Namespace: "telegram"
```

### Component Architecture

#### MemoryEngine (Abstract Base Class)
- **Purpose**: Defines the interface for all memory engines
- **Key Methods**:
  - `read_long_term(namespace: str) -> str`
  - `write_long_term(content: str, namespace: str) -> None`
  - `append_history(entry: str, namespace: str) -> None`
  - `get_memory_context(namespace: str) -> str`
  - `create_namespace(namespace: str) -> None`

#### LocalMemoryEngine
- **Purpose**: File-based memory storage (current system)
- **Storage Structure**:
  ```
  workspace/
  └── memory/
      ├── {namespace}/
      │   ├── MEMORY.md
      │   └── HISTORY.md
      └── {namespace}.subagent_{id}/
          ├── MEMORY.md
          └── HISTORY.md
  ```

#### Mem0MemoryEngine
- **Purpose**: Integration with mem0 library
- **Key Features**:
  - Uses namespace as mem0 user_id
  - Automatic vector storage and retrieval
  - Semantic search capabilities

#### MemoryConsolidator
- **Purpose**: Manages memory consolidation logic
- **Responsibilities**:
  - Token-based consolidation triggers
  - LLM-powered summarization
  - Session offset management

#### SubagentManager
- **Purpose**: Manages subagent lifecycle and memory
- **New Responsibilities**:
  - Subagent namespace creation
  - Memory context injection
  - Independent consolidation

### Namespace Hierarchy

```
{instance_namespace}/                    # e.g., "telegram"
├── MEMORY.md                           # Long-term facts
├── HISTORY.md                          # Event log
├── {instance_namespace}.subagent_{id}/ # Subagent memory
│   ├── MEMORY.md
│   └── HISTORY.md
└── {instance_namespace}.subagent_{id}/
    ├── MEMORY.md
    └── HISTORY.md
```

## API Design

### Configuration API

```python
@dataclass
class MemoryConfig:
    engine: str = "local"                    # Engine type
    namespace: str = ""                      # Explicit namespace
    subagents_enabled: bool = True           # Enable subagent memory
    parameters: Mem0Config = field(default_factory=Mem0Config)  # Engine parameters

@dataclass
class Mem0Config:
    api_key: str = ""
    base_url: str = ""
    model: str = "text-embedding-ada-002"
```

### Engine Interface

```python
class MemoryEngine(ABC):
    @abstractmethod
    async def read_long_term(self, namespace: str = "main") -> str:
        """Read long-term memory content for namespace."""
        pass

    @abstractmethod
    async def write_long_term(self, content: str, namespace: str = "main") -> None:
        """Write long-term memory content for namespace."""
        pass

    @abstractmethod
    async def append_history(self, entry: str, namespace: str = "main") -> None:
        """Append entry to history log for namespace."""
        pass

    @abstractmethod
    async def get_memory_context(self, namespace: str = "main") -> str:
        """Get formatted memory context for prompts."""
        pass

    @abstractmethod
    async def create_namespace(self, namespace: str) -> None:
        """Create isolated memory namespace."""
        pass
```

### Factory Pattern

```python
def create_memory_engine(config: MemoryConfig, workspace: Path) -> MemoryEngine:
    """Factory function for memory engines."""
    if config.engine == "local":
        return LocalMemoryEngine(workspace)
    elif config.engine == "mem0":
        return Mem0MemoryEngine(config.parameters)
    else:
        raise ValueError(f"Unknown memory engine: {config.engine}")
```

## Implementation Status

### ✅ Completed (Phase 1: Core Infrastructure)

#### Abstract Base Class
- ✅ `MemoryEngine` abstract base class with all required methods
- ✅ Comprehensive test suite for interface contract
- ✅ Async method signatures for all operations

#### Local Memory Engine
- ✅ `LocalMemoryEngine` implementation with namespace isolation
- ✅ File-based storage using MEMORY.md and HISTORY.md per namespace
- ✅ Async file I/O operations with thread pool execution
- ✅ Complete test coverage for all methods

#### Configuration Schema
- ✅ `MemoryConfig` and `Mem0Config` classes added to schema
- ✅ Integration with `AgentDefaults` configuration
- ✅ Namespace auto-resolution from config file paths
- ✅ Backward compatibility maintained

#### Factory Pattern
- ✅ `create_memory_engine()` factory function
- ✅ Support for multiple engine types
- ✅ Proper error handling for unknown engines

#### Testing Infrastructure
- ✅ Unit tests for all components
- ✅ Async test support with pytest-asyncio
- ✅ Test fixtures for temporary workspaces
- ✅ Comprehensive test coverage

### 🔄 In Progress (Phase 2: Instance Isolation)

#### Agent Loop Integration
- 🔄 Update `AgentLoop` to use memory engine factory
- 🔄 Integrate namespace resolution
- 🔄 Update `MemoryConsolidator` for engine abstraction

#### Context Builder Updates
- 🔄 Modify `ContextBuilder` to use memory engines
- 🔄 Update system prompt generation

### 📋 Planned (Phase 3-5)

#### Subagent Memory
- 📋 Update `SubagentManager` for independent memory
- 📋 Implement subagent namespace generation
- 📋 Add memory context to subagent prompts

#### Mem0 Integration
- ✅ Implement `Mem0MemoryEngine`
- ✅ Add mem0 dependencies
- ✅ Create mem0-specific configuration

#### Migration & Validation
- 📋 Data migration tools
- 📋 Performance benchmarking
- 📋 End-to-end testing

## Testing Strategy

### Unit Testing
- **MemoryEngine Interface**: Mock implementations for all methods
- **LocalMemoryEngine**: File I/O operations, namespace isolation
- **Mem0MemoryEngine**: API integration, error handling
- **MemoryConsolidator**: Token calculations, LLM interactions
- **Configuration**: Schema validation, namespace resolution

### Integration Testing
- **Instance Isolation**: Multiple agent instances with different namespaces
- **Subagent Memory**: Subagent creation, memory independence
- **Engine Switching**: Migration between local and mem0
- **Performance**: Memory operations under load

### Test Structure
```
tests/
├── unit/
│   ├── test_memory_engines.py
│   ├── test_memory_config.py
│   └── test_namespace_resolution.py
├── integration/
│   ├── test_instance_isolation.py
│   ├── test_subagent_memory.py
│   └── test_engine_migration.py
└── fixtures/
    ├── sample_memory_config.json
    └── mock_memory_data/
```

### Test-Driven Development Approach
1. Write failing test for new functionality
2. Implement minimal code to pass test
3. Refactor for cleanliness
4. Repeat for next functionality

## Migration Plan

### Phase 1: Backward Compatibility
- Existing installations continue using local engine
- Auto-generated namespaces prevent conflicts
- No changes to existing config files required

### Phase 2: Gradual Adoption
- Users can opt into new memory engines
- Configuration validation prevents misconfigurations
- Rollback to local engine if issues occur

### Phase 3: Data Migration
- Provide migration tools for existing memory data
- Support export/import between engines
- Validate data integrity during migration

## Risk Assessment

### High Risk
- **Memory Data Loss**: Mitigation - comprehensive backups, atomic operations
- **Performance Degradation**: Mitigation - benchmarking, optimization
- **API Breaking Changes**: Mitigation - backward compatibility guarantees

### Medium Risk
- **Third-party Dependencies**: Mitigation - vendor evaluation, fallback mechanisms
- **Configuration Complexity**: Mitigation - clear documentation, validation
- **Namespace Collisions**: Mitigation - robust namespace generation

### Low Risk
- **Subagent Memory Overhead**: Mitigation - optional feature, monitoring
- **Engine Switching**: Mitigation - tested migration paths

## Success Criteria

1. **Functionality**: All memory operations work across engines
2. **Isolation**: Complete memory separation between instances
3. **Performance**: <5% performance impact on agent responses
4. **Compatibility**: Zero breaking changes for existing users
5. **Test Coverage**: >90% code coverage for new components
6. **Documentation**: Complete user and developer documentation

## Timeline

- **Week 1-2**: Core infrastructure and local engine ✅
- **Week 3**: Instance and subagent isolation ✅
- **Week 4**: Mem0 integration and testing ✅
- **Week 5**: Validation, documentation, and deployment

## Dependencies

- **mem0**: ^0.1.0 (optional dependency)
- **pydantic**: Already present
- **pathlib**: Already present
- **asyncio**: Already present

## Open Questions

1. Should subagents inherit memory from parent agent?
2. How to handle memory engine failures gracefully?
3. What level of semantic search should be exposed?
4. How to optimize memory context for different prompt sizes?
