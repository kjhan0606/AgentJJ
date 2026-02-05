"""Voice input button widget."""

from textual.app import ComposeResult
from textual.widgets import Button, Static
from textual.reactive import reactive
from textual.message import Message

from ..voice_input import VoiceInputManager, VoiceInputState, VoiceResult, get_voice_manager


class VoiceButton(Button):
    """Button for voice input with visual feedback."""

    DEFAULT_CSS = """
    VoiceButton {
        min-width: 12;
    }

    VoiceButton.listening {
        background: $error;
        color: $text;
    }

    VoiceButton.processing {
        background: $warning;
        color: $text;
    }

    VoiceButton.disabled {
        opacity: 0.5;
    }
    """

    class VoiceResult(Message):
        """Message sent when voice recognition completes."""

        def __init__(self, text: str, error: str = "") -> None:
            self.text = text
            self.error = error
            super().__init__()

    state = reactive(VoiceInputState.IDLE)

    def __init__(self, **kwargs):
        """Initialize the voice button."""
        label = "🎙️ Voice"
        super().__init__(label, **kwargs)
        self.voice_manager = get_voice_manager()

        if not self.voice_manager.is_available:
            self.add_class("disabled")
            self.disabled = True

        # Set state callback
        self.voice_manager.set_state_callback(self._on_state_change)

    def _on_state_change(self, state: VoiceInputState) -> None:
        """Handle voice state changes."""
        self.state = state

    def watch_state(self, state: VoiceInputState) -> None:
        """React to state changes."""
        # Remove all state classes
        self.remove_class("listening", "processing")

        if state == VoiceInputState.LISTENING:
            self.add_class("listening")
            self.label = "🔴 Listening..."
        elif state == VoiceInputState.PROCESSING:
            self.add_class("processing")
            self.label = "⏳ Processing..."
        else:
            self.label = "🎙️ Voice"

    async def on_click(self) -> None:
        """Handle click to start voice input."""
        if not self.voice_manager.is_available:
            self.post_message(self.VoiceResult(
                text="",
                error="Voice input not available"
            ))
            return

        if self.state == VoiceInputState.LISTENING:
            return  # Already listening

        result = await self.voice_manager.listen_and_recognize()
        self.post_message(self.VoiceResult(
            text=result.text,
            error=result.error or ""
        ))


class VoiceIndicator(Static):
    """Visual indicator for voice input state."""

    DEFAULT_CSS = """
    VoiceIndicator {
        width: auto;
        height: 1;
        padding: 0 1;
    }

    VoiceIndicator.hidden {
        display: none;
    }

    VoiceIndicator.listening {
        color: $error;
        text-style: bold;
    }

    VoiceIndicator.processing {
        color: $warning;
    }
    """

    state = reactive(VoiceInputState.IDLE)

    def __init__(self, **kwargs):
        """Initialize the indicator."""
        super().__init__("", **kwargs)
        self.add_class("hidden")

    def watch_state(self, state: VoiceInputState) -> None:
        """React to state changes."""
        self.remove_class("hidden", "listening", "processing")

        if state == VoiceInputState.IDLE:
            self.add_class("hidden")
            self.update("")
        elif state == VoiceInputState.LISTENING:
            self.add_class("listening")
            self.update("🔴 Listening... Speak now")
        elif state == VoiceInputState.PROCESSING:
            self.add_class("processing")
            self.update("⏳ Recognizing speech...")
        elif state == VoiceInputState.ERROR:
            self.update("❌ Voice input error")

    def set_state(self, state: VoiceInputState) -> None:
        """Set the state."""
        self.state = state
