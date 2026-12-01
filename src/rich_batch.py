"""Bound outstanding work and isolate individual biography failures.

Each worker owns one person's stage directory. The caller publishes completed
profiles and failure records; no failure causes a new statistical draw.
"""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import signal
from threading import Event


class GracefulStop:
    """Signals stop admission; already-dispatched requests finish and persist."""

    def __init__(self):
        self.event = Event()
        self.previous = {}

    def request(self, signum=None, frame=None):
        self.event.set()

    def __call__(self):
        return self.event.is_set()

    def __enter__(self):
        for name in ("SIGUSR1", "SIGTERM"):
            signum = getattr(signal, name, None)
            if signum is not None:
                self.previous[signum] = signal.signal(signum, self.request)
        return self

    def __exit__(self, *exc):
        for signum, previous in self.previous.items():
            signal.signal(signum, previous)


def run_bounded(rows, generate, workers, stop_requested=lambda: False):
    """Yield (row, result, error), with at most `workers` futures in memory.

    Ordinary per-person exceptions are outcomes. KeyboardInterrupt/SystemExit
    propagate, and no new people are scheduled after the consumer stops.
    """
    if type(workers) is not int or workers < 1:
        raise ValueError("workers must be a positive integer")
    source = iter(rows)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {}

        def fill():
            while len(pending) < workers and not stop_requested():
                try:
                    row = next(source)
                except StopIteration:
                    break
                pending[pool.submit(generate, row)] = row

        fill()
        try:
            while pending:
                ready, _ = wait(pending, return_when=FIRST_COMPLETED)
                for future in ready:
                    row = pending.pop(future)
                    try:
                        result = future.result()
                    except Exception as error:
                        yield row, None, error
                    else:
                        yield row, result, None
                fill()
        finally:
            for future in pending:
                future.cancel()
