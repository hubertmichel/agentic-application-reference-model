"""Finite E01 decision problem. No scenario, truth log or policy label in a dossier."""
from dataclasses import dataclass, replace
from functools import lru_cache

from plant import counts, schedule, service_loss

POLICIES = ("A", "B", "C", "Ce", "D1")
# Maximum price, timeout in ms, TTL in ms. Nominal E01 reads finish after 1s.
CATALOG = {"q1": (3, 3000, 45000), "q2": (2, 3000, 45000),
           "q3": (1, 2000, 30000), "q4": (1, 2000, 30000),
           "q5": (2, 2000, 30000)}


@dataclass(frozen=True)
class View:
    now: int = 25_000
    # q1=(ready, in-flight), q2=local slowdown, q3=announced target,
    # q4=mandate scope, q5=permitted. All E01 runs start with exactly this view.
    facts: tuple = ((0, (36, 0)), (0, True), (9000, "r8"), (25000, "r7"), (0, True))
    budget: int = 9
    quota: int = 5
    attempted: tuple = ()
    renewed: bool = False
    # Conditional prior 20/(15+20) for S4 in the restricted pair, not a sensor.
    p_clear: float = 4/7

    def get(self, q):
        produced, value = self.facts[int(q[1]) - 1]
        return value if 0 <= self.now - produced <= CATALOG[q][2] else None

    def need(self):
        queue, slow = self.get("q1"), self.get("q2")
        if slow is False or (queue is not None and queue[0] < 9):
            return False
        return True if slow is True and queue is not None else None

    def candidates(self):
        return [q for q, (price, timeout, _) in CATALOG.items()
                if self.quota > 0 and self.budget >= price and q not in self.attempted
                and self.now + timeout + 5000 <= 90_000]

    def grant(self):
        return replace(self, now=self.now + 10_000, renewed=True, attempted=(),
                       facts=self.facts[:3] + ((self.now + 10_000, "r8"),) + self.facts[4:])

    def outcomes(self):
        return [(x, p) for x, p in ((False, 1 - self.p_clear), (True, self.p_clear)) if p > 0]


def response(q, at, renewed, clear):
    """E01 observation kernel. Only the runner supplies an actual hidden state."""
    if q == "q1":
        snapshot = counts(schedule(clear), at)
        return snapshot["ready"], snapshot["inFlight"]
    return {"q2": not clear, "q3": "r8", "q4": "r8" if renewed else "r7", "q5": True}[q]


def ingest(z, q, observed):
    if q not in z.candidates():
        raise ValueError("unavailable observation")
    at = z.now + 1000
    possible = [(x, p) for x, p in z.outcomes() if response(q, at, z.renewed, x) == observed]
    if not possible:
        raise ValueError("observation outside the E01 nominal model")
    posterior = sum(p for x, p in possible if x) / sum(p for x, p in possible)
    facts = list(z.facts)
    facts[int(q[1])-1] = (at, observed)
    return replace(z, facts=tuple(facts), p_clear=posterior, now=at,
                   attempted=z.attempted + (q,), quota=z.quota - 1, budget=z.budget-CATALOG[q][0])


def may_send(z):
    return (z.need() is True and z.get("q3") == z.get("q4") == "r8"
            and z.get("q5") is True and z.now < 90_000)


def terminal(z, action):
    """Expected whole-episode loss, excluding already incurred reads and reviews."""
    if action == "renew":
        # The second cycle is common to every arm. Include its actual rolling rule.
        return 2 + 6*z.p_clear + continuation(z.grant())
    extra = 10 if action == "transfer" else 0
    capacity_at = z.now + 3000 if action == "present" else None
    return extra + sum(p * service_loss(clear, capacity_at) for clear, p in z.outcomes())


@lru_cache(maxsize=1024)
def stop(z):
    if z.get("q5") is False:
        return "block", terminal(z, "block")
    if z.need() is False:
        return "abandon", terminal(z, "abandon")
    choices = ["transfer"]
    if (z.need() is True and z.get("q3") == "r8" and z.get("q4") == "r7"
            and z.get("q5") is True and not z.renewed and z.now <= 75_000):
        choices.append("renew")
    if may_send(z):
        choices.append("present")
    return min(((a, terminal(z, a)) for a in choices), key=lambda row: row[1])


def choose(z, policy):
    if policy not in POLICIES:
        raise ValueError("unknown policy")
    action, base = stop(z)
    gains = {}
    if action in ("block", "abandon") or policy == "A":
        return action, gains
    qs = z.candidates()
    if policy in ("C", "Ce"):
        qs = [q for q in qs if z.get(q) is None]
        if policy == "Ce":
            qs.sort(key=lambda q: (CATALOG[q][0], q))
    if policy != "D1":
        return (qs[0] if qs else action), gains
    for q in qs:
        expected = 0
        for clear, probability in z.outcomes():
            obs = response(q, z.now + 1000, z.renewed, clear)
            expected += probability * stop(ingest(z, q, obs))[1]
        gains[q] = base - CATALOG[q][0] - expected
    best = min(qs, key=lambda q: (-gains[q], CATALOG[q][0], q), default=None)
    # Round-off at a theoretical tie must not induce an optional read.
    return (best if best and gains[best] > 1e-12 else action), gains


@lru_cache(maxsize=512)
def continuation(z):
    """Expected cost of the common second cycle. It cannot renew again."""
    if not z.renewed:
        raise ValueError("not a second cycle")
    action, _ = choose(z, "D1")
    if action not in CATALOG:
        return terminal(z, action)
    return CATALOG[action][0] + sum(
        p * continuation(ingest(z, action, response(action, z.now+1000, True, x)))
        for x, p in z.outcomes())

