from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from dataclasses import dataclass
from typing import Callable, Generic, TypeVar

T = TypeVar("T")


@dataclass(slots=True)
class AgentUsageSnapshot:
    model: str
    requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    def to_dict(self) -> dict[str, int | str]:
        return {
            "model": self.model,
            "requests": self.requests,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass(slots=True)
class AgentExecutionMeta:
    attempts: int = 1
    retries_used: int = 0
    timeout_seconds: int = 0
    timed_out: bool = False

    def to_dict(self) -> dict[str, int | bool]:
        return {
            "attempts": self.attempts,
            "retries_used": self.retries_used,
            "timeout_seconds": self.timeout_seconds,
            "timed_out": self.timed_out,
        }


@dataclass(slots=True)
class AgentExecutionResult(Generic[T]):
    output: T | None = None
    usage: AgentUsageSnapshot | None = None
    meta: AgentExecutionMeta | None = None
    error: str | None = None

    @property
    def used_llm(self) -> bool:
        return self.usage is not None and self.usage.requests > 0


@dataclass(slots=True)
class RetryResult(Generic[T]):
    value: T
    meta: AgentExecutionMeta


def run_with_retry(
    fn: Callable[[], T],
    *,
    timeout_seconds: float = 20.0,
    attempts: int = 2,
) -> RetryResult[T]:
    last_error: Exception | None = None
    timed_out = False

    for attempt in range(1, attempts + 1):
        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(fn)
        try:
            result = future.result(timeout=timeout_seconds)
            return RetryResult(
                value=result,
                meta=AgentExecutionMeta(
                    attempts=attempt,
                    retries_used=max(0, attempt - 1),
                    timeout_seconds=int(timeout_seconds),
                    timed_out=timed_out,
                ),
            )
        except FutureTimeoutError as exc:
            future.cancel()
            timed_out = True
            last_error = TimeoutError(f"Agent call timed out after {timeout_seconds:.0f}s.")
        except Exception as exc:  # noqa: BLE001
            last_error = exc
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

        if attempt == attempts and last_error is not None:
            raise last_error

    raise RuntimeError("Agent execution failed without a captured exception.")
