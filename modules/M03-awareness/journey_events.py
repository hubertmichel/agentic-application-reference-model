"""Reduce anonymous, independently verified attempts. Never send order or user identifiers."""
from datetime import datetime, timezone
from journeys import J


def check(journey, evidence):
    keys = {
        'identity': ('authenticated','expectedAccount'),
        'basket': ('added','quantityUpdated','removed'),
        'order': ('confirmed','newHistoryEntry'),
        'payment': ('simulatorApproved','sameOrder'),
    }[journey]
    if not isinstance(evidence, dict) or set(evidence) != set(keys):
        raise ValueError('missing or unexpected evidence')
    if not all(type(v) is bool for v in evidence.values()):
        raise ValueError('unknown result')
    return all(evidence.values())


def reduce_batch(journey, attempts, now):
    spec = next(j for j in J if j['id']==journey)
    if len(attempts)!=5 or sorted(a['attempt'] for a in attempts)!=[1,2,3,4,5]:
        raise ValueError('expected five distinct attempts')
    success = fast = 0
    times = []
    for a in attempts:
        if set(a) != {'attempt','when','ms','evidence'} or type(a['attempt']) is not int:
            raise ValueError('invalid fields')
        if type(a['ms']) is not int or a['ms']<0:
            raise ValueError('invalid duration')
        stamp = datetime.fromisoformat(a['when'].replace('Z','+00:00'))
        if stamp.tzinfo is None or not 0 <= (now-stamp).total_seconds() < 900:
            raise ValueError('stale or future result')
        times.append(stamp)
        passed = check(journey,a['evidence'])
        success += passed
        fast += passed and a['ms'] <= spec['budgetMs']
    return dict(TimeGenerated=max(times).astimezone(timezone.utc).isoformat(),
                Journey=journey,Started=5,Succeeded=success,Fast=fast,
                SlowestMs=max(a['ms'] for a in attempts))
