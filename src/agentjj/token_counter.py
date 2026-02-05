"""Token counting utilities for AgentJJ."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

# Approximate token ratios for different languages
# These are rough estimates - actual tokenization varies by model
CHARS_PER_TOKEN = {
    "english": 4.0,
    "korean": 2.0,    # Korean uses more tokens per character
    "chinese": 1.5,
    "japanese": 2.0,
    "code": 3.5,
    "default": 3.5,
}

# Model context limits
MODEL_CONTEXT_LIMITS = {
    "gemini-2.0-flash": 1000000,     # 1M tokens
    "gemini-1.5-flash": 1000000,     # 1M tokens
    "gemini-1.5-pro": 2000000,       # 2M tokens
    "claude-3-opus": 200000,
    "claude-3-sonnet": 200000,
    "claude-3-haiku": 200000,
    "default": 100000,
}


@dataclass
class TokenUsage:
    """Token usage statistics."""
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    def add(self, input_tokens: int = 0, output_tokens: int = 0) -> None:
        """Add tokens to usage."""
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.total_tokens = self.input_tokens + self.output_tokens


@dataclass
class SessionTokens:
    """Token tracking for a session."""
    gemini_usage: TokenUsage = field(default_factory=TokenUsage)
    claude_usage: TokenUsage = field(default_factory=TokenUsage)
    current_context_tokens: int = 0
    model_limit: int = 1000000

    @property
    def total_used(self) -> int:
        """Get total tokens used in session."""
        return self.gemini_usage.total_tokens + self.claude_usage.total_tokens

    @property
    def context_percentage(self) -> float:
        """Get context window usage percentage."""
        if self.model_limit == 0:
            return 0.0
        return (self.current_context_tokens / self.model_limit) * 100


class TokenCounter:
    """Counter for tracking token usage."""

    def __init__(self, model_id: str = "gemini-2.0-flash"):
        """Initialize the token counter."""
        self.model_id = model_id
        self.session_tokens = SessionTokens()
        self._update_model_limit()

    def _update_model_limit(self) -> None:
        """Update the model context limit."""
        self.session_tokens.model_limit = MODEL_CONTEXT_LIMITS.get(
            self.model_id, MODEL_CONTEXT_LIMITS["default"]
        )

    def set_model(self, model_id: str) -> None:
        """Set the current model."""
        self.model_id = model_id
        self._update_model_limit()

    def estimate_tokens(self, text: str, language: str = "default") -> int:
        """Estimate token count for text.

        Args:
            text: Text to estimate
            language: Language hint for better estimation

        Returns:
            Estimated token count
        """
        if not text:
            return 0

        chars_per_token = CHARS_PER_TOKEN.get(language, CHARS_PER_TOKEN["default"])

        # Detect language if not specified
        if language == "default":
            chars_per_token = self._detect_language_ratio(text)

        return max(1, int(len(text) / chars_per_token))

    def _detect_language_ratio(self, text: str) -> float:
        """Detect language and return appropriate chars per token ratio."""
        if not text:
            return CHARS_PER_TOKEN["default"]

        # Count character types
        korean_chars = sum(1 for c in text if '\uAC00' <= c <= '\uD7A3')
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        japanese_chars = sum(1 for c in text if '\u3040' <= c <= '\u30ff')
        code_indicators = text.count('{') + text.count('}') + text.count(';') + text.count('(')

        total = len(text)
        if total == 0:
            return CHARS_PER_TOKEN["default"]

        # Determine dominant type
        if korean_chars / total > 0.3:
            return CHARS_PER_TOKEN["korean"]
        elif chinese_chars / total > 0.3:
            return CHARS_PER_TOKEN["chinese"]
        elif japanese_chars / total > 0.3:
            return CHARS_PER_TOKEN["japanese"]
        elif code_indicators / total > 0.05:
            return CHARS_PER_TOKEN["code"]

        return CHARS_PER_TOKEN["english"]

    def add_gemini_usage(self, input_text: str, output_text: str) -> TokenUsage:
        """Record Gemini API usage."""
        input_tokens = self.estimate_tokens(input_text)
        output_tokens = self.estimate_tokens(output_text)

        self.session_tokens.gemini_usage.add(input_tokens, output_tokens)
        self.session_tokens.current_context_tokens += input_tokens + output_tokens

        return TokenUsage(input_tokens, output_tokens, input_tokens + output_tokens)

    def add_claude_usage(self, input_text: str, output_text: str) -> TokenUsage:
        """Record Claude API usage."""
        input_tokens = self.estimate_tokens(input_text)
        output_tokens = self.estimate_tokens(output_text)

        self.session_tokens.claude_usage.add(input_tokens, output_tokens)

        return TokenUsage(input_tokens, output_tokens, input_tokens + output_tokens)

    def reset_session(self) -> None:
        """Reset session token counts."""
        self.session_tokens = SessionTokens()
        self._update_model_limit()

    def get_context_status(self) -> str:
        """Get formatted context status."""
        used = self.session_tokens.current_context_tokens
        limit = self.session_tokens.model_limit
        percentage = self.session_tokens.context_percentage

        if percentage < 50:
            status = "🟢"
        elif percentage < 80:
            status = "🟡"
        else:
            status = "🔴"

        return f"{status} {used:,}/{limit:,} ({percentage:.1f}%)"

    def get_session_summary(self) -> str:
        """Get formatted session summary."""
        g = self.session_tokens.gemini_usage
        c = self.session_tokens.claude_usage

        return f"""
📊 Token Usage Summary
━━━━━━━━━━━━━━━━━━━━━━
Gemini:
  Input:  {g.input_tokens:>8,} tokens
  Output: {g.output_tokens:>8,} tokens
  Total:  {g.total_tokens:>8,} tokens

Claude:
  Input:  {c.input_tokens:>8,} tokens
  Output: {c.output_tokens:>8,} tokens
  Total:  {c.total_tokens:>8,} tokens

Context: {self.get_context_status()}
"""


# Global instance
_token_counter: Optional[TokenCounter] = None


def get_token_counter() -> TokenCounter:
    """Get the global token counter instance."""
    global _token_counter
    if _token_counter is None:
        _token_counter = TokenCounter()
    return _token_counter
