"""Notification sounds for AgentJJ."""

import asyncio
import sys
from enum import Enum
from pathlib import Path
from typing import Optional

# Try to import sound libraries
try:
    import simpleaudio as sa
    SIMPLEAUDIO_AVAILABLE = True
except ImportError:
    SIMPLEAUDIO_AVAILABLE = False


class SoundType(Enum):
    """Types of notification sounds."""
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    NOTIFICATION = "notification"
    START = "start"
    COMPLETE = "complete"


class SoundManager:
    """Manager for notification sounds."""

    # Simple beep frequencies for fallback
    FREQUENCIES = {
        SoundType.SUCCESS: [(880, 0.1), (1100, 0.15)],  # Happy ascending
        SoundType.ERROR: [(440, 0.2), (330, 0.3)],       # Sad descending
        SoundType.WARNING: [(660, 0.1), (660, 0.1)],     # Double beep
        SoundType.NOTIFICATION: [(880, 0.15)],           # Single high beep
        SoundType.START: [(440, 0.1)],                   # Low beep
        SoundType.COMPLETE: [(660, 0.1), (880, 0.1), (1100, 0.15)],  # Ascending
    }

    def __init__(self, enabled: bool = True, volume: float = 0.5):
        """Initialize the sound manager."""
        self.enabled = enabled
        self.volume = max(0.0, min(1.0, volume))
        self._playing = False

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable sounds."""
        self.enabled = enabled

    def set_volume(self, volume: float) -> None:
        """Set volume (0.0 to 1.0)."""
        self.volume = max(0.0, min(1.0, volume))

    async def play(self, sound_type: SoundType) -> None:
        """Play a notification sound."""
        if not self.enabled or self._playing:
            return

        self._playing = True
        try:
            await self._play_beep(sound_type)
        finally:
            self._playing = False

    async def _play_beep(self, sound_type: SoundType) -> None:
        """Play beep sounds using terminal bell or simpleaudio."""
        if SIMPLEAUDIO_AVAILABLE:
            await self._play_with_simpleaudio(sound_type)
        else:
            # Fallback to terminal bell
            await self._play_terminal_bell()

    async def _play_terminal_bell(self) -> None:
        """Play terminal bell."""
        sys.stdout.write('\a')
        sys.stdout.flush()

    async def _play_with_simpleaudio(self, sound_type: SoundType) -> None:
        """Play sound using simpleaudio."""
        import numpy as np

        sample_rate = 44100
        frequencies = self.FREQUENCIES.get(sound_type, [(440, 0.1)])

        audio_data = []
        for freq, duration in frequencies:
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            wave = np.sin(freq * 2 * np.pi * t)

            # Apply envelope
            envelope = np.ones_like(wave)
            attack = int(0.01 * sample_rate)
            release = int(0.05 * sample_rate)
            envelope[:attack] = np.linspace(0, 1, attack)
            envelope[-release:] = np.linspace(1, 0, release)
            wave = wave * envelope

            audio_data.extend(wave)

        # Convert to 16-bit audio
        audio = np.array(audio_data) * self.volume * 32767
        audio = audio.astype(np.int16)

        # Play asynchronously
        play_obj = sa.play_buffer(audio, 1, 2, sample_rate)

        # Don't block - let it play in background
        await asyncio.sleep(0.01)

    def play_sync(self, sound_type: SoundType) -> None:
        """Play sound synchronously (for non-async contexts)."""
        if not self.enabled:
            return

        # Simple terminal bell
        sys.stdout.write('\a')
        sys.stdout.flush()


# Global sound manager instance
_sound_manager: Optional[SoundManager] = None


def get_sound_manager() -> SoundManager:
    """Get the global sound manager."""
    global _sound_manager
    if _sound_manager is None:
        _sound_manager = SoundManager()
    return _sound_manager
