"""Auto-retry functionality with exponential backoff."""

import asyncio
import random
from dataclasses import dataclass
from typing import Any, Callable, Optional, Type, TypeVar, Union
from functools import wraps

T = TypeVar('T')


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    max_retries: int = 3
    base_delay: float = 1.0          # Initial delay in seconds
    max_delay: float = 60.0          # Maximum delay
    exponential_base: float = 2.0    # Exponential backoff multiplier
    jitter: bool = True              # Add random jitter
    retry_on: tuple = (Exception,)   # Exception types to retry on


class RetryError(Exception):
    """Raised when all retries are exhausted."""

    def __init__(self, message: str, last_error: Exception, attempts: int):
        super().__init__(message)
        self.last_error = last_error
        self.attempts = attempts


def calculate_delay(
    attempt: int,
    config: RetryConfig
) -> float:
    """Calculate delay for next retry attempt."""
    delay = config.base_delay * (config.exponential_base ** attempt)
    delay = min(delay, config.max_delay)

    if config.jitter:
        # Add up to 25% jitter
        jitter = random.uniform(0, delay * 0.25)
        delay += jitter

    return delay


async def async_retry(
    func: Callable[..., T],
    *args,
    config: Optional[RetryConfig] = None,
    on_retry: Optional[Callable[[int, Exception, float], None]] = None,
    **kwargs
) -> T:
    """Execute an async function with retry logic.

    Args:
        func: Async function to execute
        *args: Positional arguments for func
        config: Retry configuration
        on_retry: Callback called on each retry (attempt, error, delay)
        **kwargs: Keyword arguments for func

    Returns:
        Result of successful function call

    Raises:
        RetryError: If all retries are exhausted
    """
    if config is None:
        config = RetryConfig()

    last_error: Optional[Exception] = None

    for attempt in range(config.max_retries + 1):
        try:
            return await func(*args, **kwargs)
        except config.retry_on as e:
            last_error = e

            if attempt >= config.max_retries:
                break

            delay = calculate_delay(attempt, config)

            if on_retry:
                on_retry(attempt + 1, e, delay)

            await asyncio.sleep(delay)

    raise RetryError(
        f"Failed after {config.max_retries + 1} attempts",
        last_error,
        config.max_retries + 1
    )


def sync_retry(
    func: Callable[..., T],
    *args,
    config: Optional[RetryConfig] = None,
    on_retry: Optional[Callable[[int, Exception, float], None]] = None,
    **kwargs
) -> T:
    """Execute a sync function with retry logic.

    Args:
        func: Function to execute
        *args: Positional arguments for func
        config: Retry configuration
        on_retry: Callback called on each retry (attempt, error, delay)
        **kwargs: Keyword arguments for func

    Returns:
        Result of successful function call

    Raises:
        RetryError: If all retries are exhausted
    """
    import time

    if config is None:
        config = RetryConfig()

    last_error: Optional[Exception] = None

    for attempt in range(config.max_retries + 1):
        try:
            return func(*args, **kwargs)
        except config.retry_on as e:
            last_error = e

            if attempt >= config.max_retries:
                break

            delay = calculate_delay(attempt, config)

            if on_retry:
                on_retry(attempt + 1, e, delay)

            time.sleep(delay)

    raise RetryError(
        f"Failed after {config.max_retries + 1} attempts",
        last_error,
        config.max_retries + 1
    )


def with_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    retry_on: tuple = (Exception,),
    on_retry: Optional[Callable[[int, Exception, float], None]] = None
):
    """Decorator to add retry logic to async functions.

    Usage:
        @with_retry(max_retries=3)
        async def my_function():
            ...
    """
    config = RetryConfig(
        max_retries=max_retries,
        base_delay=base_delay,
        retry_on=retry_on
    )

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            return await async_retry(func, *args, config=config, on_retry=on_retry, **kwargs)
        return wrapper

    return decorator


class RetryableOperation:
    """Context manager for retryable operations with status updates."""

    def __init__(
        self,
        config: Optional[RetryConfig] = None,
        status_callback: Optional[Callable[[str], None]] = None
    ):
        """Initialize the retryable operation.

        Args:
            config: Retry configuration
            status_callback: Called with status messages
        """
        self.config = config or RetryConfig()
        self.status_callback = status_callback
        self.attempt = 0
        self.last_error: Optional[Exception] = None

    def _update_status(self, message: str) -> None:
        """Update status if callback is set."""
        if self.status_callback:
            self.status_callback(message)

    async def execute(self, func: Callable[..., T], *args, **kwargs) -> T:
        """Execute function with retry logic."""
        def on_retry(attempt: int, error: Exception, delay: float):
            self._update_status(
                f"⚠️ 재시도 {attempt}/{self.config.max_retries} "
                f"({delay:.1f}초 후): {str(error)[:50]}"
            )

        return await async_retry(
            func,
            *args,
            config=self.config,
            on_retry=on_retry,
            **kwargs
        )
