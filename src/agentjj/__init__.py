"""AgentJJ - Gemini + Claude-code integrated TUI application."""

__version__ = "0.3.0"

# Core exports
from .config import Config, FileRequestMode
from .sounds import SoundManager, SoundType
from .token_counter import TokenCounter
from .cost_tracker import CostTracker
from .auto_retry import async_retry, sync_retry, with_retry, RetryConfig, RetryableOperation
from .prompt_chain import PromptChain, ChainStep, ChainManager
from .project_presets import PresetManager, ProjectPreset
from .image_support import ImageProcessor
from .diff_viewer import DiffViewer, DiffGenerator, DiffFormatter, FileDiff, get_diff_viewer
from .voice_input import VoiceInputManager
from .plugin_system import PluginManager, PluginHook, PluginBase
from .ssh_remote import SSHManager, SSHConfig
from .code_highlight import CodeHighlighter, highlight_code
from .vim_mode import VimMode, VimKeyHandler
from .panel_layout import LayoutManager, SplitDirection

__all__ = [
    "__version__",
    "Config",
    "FileRequestMode",
    "SoundManager",
    "SoundType",
    "TokenCounter",
    "CostTracker",
    "async_retry",
    "sync_retry",
    "with_retry",
    "RetryConfig",
    "RetryableOperation",
    "PromptChain",
    "ChainStep",
    "ChainManager",
    "PresetManager",
    "ProjectPreset",
    "ImageProcessor",
    "DiffViewer",
    "DiffGenerator",
    "DiffFormatter",
    "FileDiff",
    "get_diff_viewer",
    "VoiceInputManager",
    "PluginManager",
    "PluginHook",
    "PluginBase",
    "SSHManager",
    "SSHConfig",
    "CodeHighlighter",
    "highlight_code",
    "VimMode",
    "VimKeyHandler",
    "LayoutManager",
    "SplitDirection",
]
