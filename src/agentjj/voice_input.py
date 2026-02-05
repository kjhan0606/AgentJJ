"""Voice input support for AgentJJ."""

import asyncio
import tempfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional, Callable, AsyncIterator

# Try to import audio libraries
try:
    import sounddevice as sd
    import numpy as np
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False

try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False


class VoiceInputState(Enum):
    """State of voice input."""
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    ERROR = "error"


@dataclass
class VoiceResult:
    """Result of voice recognition."""
    text: str
    confidence: float = 0.0
    language: str = "ko-KR"
    error: Optional[str] = None


class VoiceInputManager:
    """Manager for voice input functionality."""

    def __init__(
        self,
        language: str = "ko-KR",
        timeout: float = 10.0,
        phrase_time_limit: float = 30.0
    ):
        """Initialize the voice input manager.

        Args:
            language: Language code for recognition
            timeout: Time to wait for speech to start
            phrase_time_limit: Maximum length of phrase
        """
        self.language = language
        self.timeout = timeout
        self.phrase_time_limit = phrase_time_limit
        self.state = VoiceInputState.IDLE
        self._recognizer: Optional["sr.Recognizer"] = None
        self._microphone: Optional["sr.Microphone"] = None
        self._on_state_change: Optional[Callable[[VoiceInputState], None]] = None

    @property
    def is_available(self) -> bool:
        """Check if voice input is available."""
        return SPEECH_RECOGNITION_AVAILABLE

    def set_state_callback(self, callback: Callable[[VoiceInputState], None]) -> None:
        """Set callback for state changes."""
        self._on_state_change = callback

    def _update_state(self, state: VoiceInputState) -> None:
        """Update state and notify callback."""
        self.state = state
        if self._on_state_change:
            self._on_state_change(state)

    async def listen_and_recognize(self) -> VoiceResult:
        """Listen for voice input and recognize speech.

        Returns:
            VoiceResult with recognized text or error
        """
        if not SPEECH_RECOGNITION_AVAILABLE:
            return VoiceResult(
                text="",
                error="Speech recognition library not available. Install with: pip install SpeechRecognition pyaudio"
            )

        self._update_state(VoiceInputState.LISTENING)

        try:
            # Run in thread pool since speech_recognition is synchronous
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, self._recognize_sync)
            return result

        except Exception as e:
            self._update_state(VoiceInputState.ERROR)
            return VoiceResult(text="", error=str(e))

        finally:
            self._update_state(VoiceInputState.IDLE)

    def _recognize_sync(self) -> VoiceResult:
        """Synchronous speech recognition."""
        recognizer = sr.Recognizer()

        with sr.Microphone() as source:
            # Adjust for ambient noise
            recognizer.adjust_for_ambient_noise(source, duration=0.5)

            try:
                # Listen for speech
                audio = recognizer.listen(
                    source,
                    timeout=self.timeout,
                    phrase_time_limit=self.phrase_time_limit
                )

                self._update_state(VoiceInputState.PROCESSING)

                # Try Google Speech Recognition
                try:
                    text = recognizer.recognize_google(
                        audio,
                        language=self.language
                    )
                    return VoiceResult(text=text, language=self.language)

                except sr.UnknownValueError:
                    return VoiceResult(
                        text="",
                        error="음성을 인식할 수 없습니다"
                    )

                except sr.RequestError as e:
                    return VoiceResult(
                        text="",
                        error=f"음성 인식 서비스 오류: {e}"
                    )

            except sr.WaitTimeoutError:
                return VoiceResult(
                    text="",
                    error="음성 입력 시간 초과"
                )

    async def listen_continuous(
        self,
        on_result: Callable[[VoiceResult], None],
        stop_phrase: str = "중지"
    ) -> None:
        """Continuously listen and recognize speech.

        Args:
            on_result: Callback for each recognition result
            stop_phrase: Phrase to stop listening
        """
        while self.state != VoiceInputState.ERROR:
            result = await self.listen_and_recognize()

            if result.error:
                on_result(result)
                if "시간 초과" not in result.error:
                    break
                continue

            on_result(result)

            if stop_phrase.lower() in result.text.lower():
                break

    def get_available_microphones(self) -> list:
        """Get list of available microphones."""
        if not SPEECH_RECOGNITION_AVAILABLE:
            return []

        try:
            return sr.Microphone.list_microphone_names()
        except Exception:
            return []


class SimpleVoiceRecorder:
    """Simple voice recorder using sounddevice."""

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        dtype: str = "int16"
    ):
        """Initialize the recorder."""
        self.sample_rate = sample_rate
        self.channels = channels
        self.dtype = dtype
        self._recording = False
        self._frames = []

    @property
    def is_available(self) -> bool:
        """Check if recording is available."""
        return SOUNDDEVICE_AVAILABLE

    async def start_recording(self) -> bool:
        """Start recording audio."""
        if not SOUNDDEVICE_AVAILABLE:
            return False

        self._frames = []
        self._recording = True

        def callback(indata, frames, time, status):
            if self._recording:
                self._frames.append(indata.copy())

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=self.dtype,
            callback=callback
        )
        self._stream.start()
        return True

    async def stop_recording(self) -> Optional[bytes]:
        """Stop recording and return audio data."""
        if not self._recording:
            return None

        self._recording = False
        self._stream.stop()
        self._stream.close()

        if not self._frames:
            return None

        audio_data = np.concatenate(self._frames, axis=0)
        return audio_data.tobytes()

    async def record_for_duration(self, duration: float) -> Optional[bytes]:
        """Record for specified duration.

        Args:
            duration: Duration in seconds

        Returns:
            Audio data as bytes
        """
        if not await self.start_recording():
            return None

        await asyncio.sleep(duration)
        return await self.stop_recording()

    def save_to_wav(self, audio_data: bytes, file_path: str) -> bool:
        """Save audio data to WAV file."""
        try:
            import wave
            import struct

            audio_array = np.frombuffer(audio_data, dtype=self.dtype)

            with wave.open(file_path, 'wb') as wav_file:
                wav_file.setnchannels(self.channels)
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(self.sample_rate)
                wav_file.writeframes(audio_array.tobytes())

            return True
        except Exception:
            return False


# Singleton instance
_voice_manager: Optional[VoiceInputManager] = None


def get_voice_manager() -> VoiceInputManager:
    """Get the global voice manager instance."""
    global _voice_manager
    if _voice_manager is None:
        _voice_manager = VoiceInputManager()
    return _voice_manager
