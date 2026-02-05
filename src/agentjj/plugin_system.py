"""Plugin system for AgentJJ extensibility."""

import importlib
import importlib.util
import inspect
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type


class PluginHook(Enum):
    """Available plugin hooks."""
    # Lifecycle hooks
    ON_APP_START = "on_app_start"
    ON_APP_EXIT = "on_app_exit"
    ON_SESSION_START = "on_session_start"
    ON_SESSION_END = "on_session_end"

    # Request hooks
    PRE_GEMINI_REQUEST = "pre_gemini_request"
    POST_GEMINI_RESPONSE = "post_gemini_response"
    PRE_CLAUDE_EXECUTION = "pre_claude_execution"
    POST_CLAUDE_EXECUTION = "post_claude_execution"

    # UI hooks
    ON_INSTRUCTION_EDIT = "on_instruction_edit"
    ON_FILE_LOAD = "on_file_load"

    # Custom command hooks
    CUSTOM_COMMAND = "custom_command"


@dataclass
class PluginMetadata:
    """Metadata for a plugin."""
    name: str
    version: str
    description: str
    author: str = ""
    homepage: str = ""
    dependencies: List[str] = field(default_factory=list)
    min_agentjj_version: str = "0.1.0"


@dataclass
class PluginCommand:
    """A custom command provided by a plugin."""
    name: str
    description: str
    handler: Callable
    usage: str = ""


class PluginBase(ABC):
    """Base class for all plugins."""

    @property
    @abstractmethod
    def metadata(self) -> PluginMetadata:
        """Return plugin metadata."""
        pass

    def on_load(self, app: Any) -> None:
        """Called when the plugin is loaded."""
        pass

    def on_unload(self) -> None:
        """Called when the plugin is unloaded."""
        pass

    def get_commands(self) -> List[PluginCommand]:
        """Return custom commands provided by this plugin."""
        return []

    def get_hooks(self) -> Dict[PluginHook, Callable]:
        """Return hooks implemented by this plugin."""
        hooks = {}

        # Auto-discover hook methods
        for hook in PluginHook:
            method_name = hook.value
            if hasattr(self, method_name):
                method = getattr(self, method_name)
                if callable(method):
                    hooks[hook] = method

        return hooks


@dataclass
class LoadedPlugin:
    """A loaded plugin instance."""
    plugin: PluginBase
    metadata: PluginMetadata
    file_path: Optional[Path] = None
    enabled: bool = True
    loaded_at: datetime = field(default_factory=datetime.now)


class PluginManager:
    """Manager for loading and managing plugins."""

    def __init__(self, plugins_dir: Optional[Path] = None):
        """Initialize the plugin manager.

        Args:
            plugins_dir: Directory containing plugins
        """
        self.plugins_dir = plugins_dir
        self.plugins: Dict[str, LoadedPlugin] = {}
        self.hooks: Dict[PluginHook, List[Callable]] = {h: [] for h in PluginHook}
        self.commands: Dict[str, PluginCommand] = {}
        self._app: Any = None

    def set_app(self, app: Any) -> None:
        """Set the application instance."""
        self._app = app

    def discover_plugins(self) -> List[Path]:
        """Discover plugins in the plugins directory.

        Returns:
            List of plugin file paths
        """
        if not self.plugins_dir or not self.plugins_dir.exists():
            return []

        plugins = []

        # Look for Python files and packages
        for item in self.plugins_dir.iterdir():
            if item.suffix == ".py" and not item.name.startswith("_"):
                plugins.append(item)
            elif item.is_dir() and (item / "__init__.py").exists():
                plugins.append(item / "__init__.py")

        return plugins

    def load_plugin(self, file_path: Path) -> Optional[LoadedPlugin]:
        """Load a plugin from file.

        Args:
            file_path: Path to plugin file

        Returns:
            LoadedPlugin if successful, None otherwise
        """
        try:
            # Generate module name from file path
            module_name = f"agentjj_plugin_{file_path.stem}"

            # Load the module
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if not spec or not spec.loader:
                return None

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Find plugin class
            plugin_class = None
            for name, obj in inspect.getmembers(module):
                if (inspect.isclass(obj) and
                    issubclass(obj, PluginBase) and
                    obj is not PluginBase):
                    plugin_class = obj
                    break

            if not plugin_class:
                return None

            # Instantiate plugin
            plugin = plugin_class()
            metadata = plugin.metadata

            # Create loaded plugin
            loaded = LoadedPlugin(
                plugin=plugin,
                metadata=metadata,
                file_path=file_path,
            )

            # Register plugin
            self.plugins[metadata.name] = loaded

            # Call on_load
            plugin.on_load(self._app)

            # Register hooks
            for hook, handler in plugin.get_hooks().items():
                self.hooks[hook].append(handler)

            # Register commands
            for cmd in plugin.get_commands():
                self.commands[cmd.name] = cmd

            return loaded

        except Exception as e:
            print(f"Failed to load plugin {file_path}: {e}")
            return None

    def unload_plugin(self, name: str) -> bool:
        """Unload a plugin.

        Args:
            name: Plugin name

        Returns:
            True if unloaded successfully
        """
        if name not in self.plugins:
            return False

        loaded = self.plugins[name]
        plugin = loaded.plugin

        # Call on_unload
        plugin.on_unload()

        # Unregister hooks
        for hook, handlers in plugin.get_hooks().items():
            for handler in handlers if isinstance(handlers, list) else [handlers]:
                if handler in self.hooks[hook]:
                    self.hooks[hook].remove(handler)

        # Unregister commands
        for cmd in plugin.get_commands():
            if cmd.name in self.commands:
                del self.commands[cmd.name]

        # Remove plugin
        del self.plugins[name]
        return True

    def load_all_plugins(self) -> int:
        """Load all discovered plugins.

        Returns:
            Number of plugins loaded
        """
        count = 0
        for file_path in self.discover_plugins():
            if self.load_plugin(file_path):
                count += 1
        return count

    def enable_plugin(self, name: str) -> bool:
        """Enable a plugin."""
        if name in self.plugins:
            self.plugins[name].enabled = True
            return True
        return False

    def disable_plugin(self, name: str) -> bool:
        """Disable a plugin."""
        if name in self.plugins:
            self.plugins[name].enabled = False
            return True
        return False

    async def execute_hook(
        self,
        hook: PluginHook,
        *args,
        **kwargs
    ) -> List[Any]:
        """Execute all handlers for a hook.

        Args:
            hook: The hook to execute
            *args: Arguments to pass to handlers
            **kwargs: Keyword arguments to pass to handlers

        Returns:
            List of results from handlers
        """
        results = []
        for handler in self.hooks[hook]:
            try:
                # Check if handler's plugin is enabled
                plugin_enabled = True
                for loaded in self.plugins.values():
                    if handler in loaded.plugin.get_hooks().values():
                        plugin_enabled = loaded.enabled
                        break

                if not plugin_enabled:
                    continue

                # Execute handler
                if inspect.iscoroutinefunction(handler):
                    result = await handler(*args, **kwargs)
                else:
                    result = handler(*args, **kwargs)

                results.append(result)

            except Exception as e:
                print(f"Hook handler error: {e}")

        return results

    def execute_command(self, name: str, *args, **kwargs) -> Any:
        """Execute a plugin command.

        Args:
            name: Command name
            *args: Arguments
            **kwargs: Keyword arguments

        Returns:
            Command result
        """
        if name not in self.commands:
            raise ValueError(f"Unknown command: {name}")

        cmd = self.commands[name]
        return cmd.handler(*args, **kwargs)

    def get_plugin_list(self) -> List[Dict[str, Any]]:
        """Get list of all plugins."""
        return [
            {
                "name": p.metadata.name,
                "version": p.metadata.version,
                "description": p.metadata.description,
                "author": p.metadata.author,
                "enabled": p.enabled,
            }
            for p in self.plugins.values()
        ]

    def get_command_list(self) -> List[Dict[str, str]]:
        """Get list of all commands."""
        return [
            {
                "name": cmd.name,
                "description": cmd.description,
                "usage": cmd.usage,
            }
            for cmd in self.commands.values()
        ]


# Example plugin template
EXAMPLE_PLUGIN = '''
"""Example AgentJJ plugin."""

from agentjj.plugin_system import PluginBase, PluginMetadata, PluginCommand, PluginHook


class MyPlugin(PluginBase):
    """Example plugin implementation."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="my-plugin",
            version="1.0.0",
            description="An example plugin",
            author="Your Name",
        )

    def on_load(self, app):
        """Called when plugin is loaded."""
        print("My plugin loaded!")

    def get_commands(self):
        """Return custom commands."""
        return [
            PluginCommand(
                name="hello",
                description="Say hello",
                handler=self.cmd_hello,
                usage="/hello [name]",
            ),
        ]

    def cmd_hello(self, name: str = "World"):
        """Hello command handler."""
        return f"Hello, {name}!"

    def pre_gemini_request(self, request: str):
        """Hook called before Gemini request."""
        print(f"Intercepted request: {request[:50]}...")
        return request  # Return modified request or original
'''


# Global instance
_plugin_manager: Optional[PluginManager] = None


def get_plugin_manager() -> PluginManager:
    """Get the global plugin manager instance."""
    global _plugin_manager
    if _plugin_manager is None:
        _plugin_manager = PluginManager()
    return _plugin_manager
