"""Muestra qué espera calcula RetryPolicy con los valores de FR-27 (sin llamar a ningún modelo)."""
import inspect

from langgraph.types import RetryPolicy

p = RetryPolicy(initial_interval=10, backoff_factor=3, max_interval=60, max_attempts=4, jitter=False)
print(p)
print("esperas (s):", [min(p.max_interval, p.initial_interval * p.backoff_factor ** i) for i in range(p.max_attempts - 1)])
print(inspect.getsource(p.retry_on))
