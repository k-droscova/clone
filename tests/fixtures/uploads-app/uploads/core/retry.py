from dataclasses import dataclass


@dataclass(frozen=True)
class RetryPolicy:
    """Decides whether and when a failed attempt is retried."""

    max_attempts: int = 5
    base_delay: float = 1.0
    max_delay: float = 60.0

    def next_delay(self, attempt: int):
        """Seconds to wait before attempt number `attempt + 1`, or None to give up."""
        if attempt >= self.max_attempts:
            return None
        return min(self.base_delay * 2 ** (attempt - 1), self.max_delay)
