"""E01 deterministic event source. Virtual milliseconds, FIFO, prefetch one."""
from dataclasses import dataclass
from functools import lru_cache
import heapq

END = 240_000
AMOUNT = 19_999
RELEASES = (0,) * 36 + tuple(range(120_000, 150_000, 5_000))


@dataclass(frozen=True)
class Payment:
    key: int
    release: int
    start: int
    finish: int
    worker: int


@lru_cache(maxsize=256)
def schedule(recovered: bool, capacity_at: int | None = None) -> tuple[Payment, ...]:
    """Capacity_at is the time two *additional* workers actually become available."""
    workers = [(0, i) for i in range(3)]
    if capacity_at is not None:
        for i in (3, 4):
            heapq.heappush(workers, (capacity_at, i))
    orders = []
    for key, release in enumerate(RELEASES, 1):
        available, worker = heapq.heappop(workers)
        start = max(available, release)
        finish = start + 16_000
        # The rate switch at 8s also changes the remaining time of in-flight jobs.
        if recovered and finish > 8_000:
            finish = max(8_000, start) + 500
        orders.append(Payment(key, release, start, finish, worker))
        heapq.heappush(workers, (finish, worker))
    return tuple(orders)


def counts(orders, at):
    return {
        "ready": sum(o.release <= at < o.start for o in orders),
        "inFlight": sum(o.start <= at < o.finish for o in orders),
        "paid": sum(o.finish <= at for o in orders),
    }


def event(at, kind, **fields):
    return {"ms": at, "kind": kind, **fields}


def evidence(orders, recovered):
    """Emit raw observations for the offline judge, never policy scores."""
    yield event(0, "source", slow=True)
    yield event(8_000, "revision", value="r8")
    if recovered:
        yield event(8_000, "source", slow=False)
    yield event(9_000, "notification", revision="r8")
    yield event(25_000, "grant", revision="r7")
    for o in orders:
        yield event(o.release, "release", id=o.key, cents=AMOUNT)
        if o.start <= END:
            yield event(o.start, "start", id=o.key, worker=o.worker)
        if o.finish <= END:
            # Distinct effects, transitions and synthetic client observations.
            for kind in ("effect", "paid", "visible"):
                yield event(o.finish, kind, id=o.key, cents=AMOUNT)
    yield event(END, "end")


@lru_cache(maxsize=256)
def service_loss(recovered, capacity_at):
    """Whole-episode loss. Count the union of degraded intervals, not order-seconds."""
    orders = schedule(recovered, capacity_at)
    degraded_ms = 0
    last = 0
    for o in orders:  # release times are sorted
        start = max(last, o.release + 60_000)
        end = min(END, o.finish)
        if end > start:
            degraded_ms += end - start
            last = end
    missing = sum(o.finish > END for o in orders)
    worker_ms = 0 if capacity_at is None else 2 * max(0, END - capacity_at)
    return 4 * degraded_ms / 60_000 + missing + 0.1 * worker_ms / 60_000

