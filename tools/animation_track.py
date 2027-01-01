"""Seekable, bounded scalar animation tracks; no engine or external dependencies."""
from bisect import bisect_right
from dataclasses import dataclass
from math import expm1, isfinite


_MODES = frozenset(("linear", "hold", "smooth", "settle"))
_LIMIT = 1e12


def _number(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected finite numeric input")
    if not -_LIMIT <= value <= _LIMIT:
        raise ValueError("number outside supported range")
    return float(value)


@dataclass(frozen=True)
class Key:
    time: float
    value: float
    mode: str = "linear"  # incoming segment


class Track:
    """A read-only-by-interface curve with exact knots and order-independent queries.

    Times may use seconds or frames, but the same unit must be used throughout.
    'settle' is duration-normalized, not a physical spring; hold jumps at the knot.
    """

    def __init__(self, keys):
        checked = []
        for key in keys:
            if (not isinstance(key, Key) or not isinstance(key.mode, str)
                    or key.mode not in _MODES):
                raise ValueError("invalid key or easing mode")
            t, v = _number(key.time), _number(key.value)
            if checked and t <= checked[-1].time:
                raise ValueError("key times must be strictly increasing")
            checked.append(Key(t, v, key.mode))
        if not checked:
            raise ValueError("empty track")
        self._keys = tuple(checked)
        self._times = tuple(k.time for k in checked)

    def sample(self, time: float) -> float:
        t = _number(time)
        j = bisect_right(self._times, t)
        if j == 0:
            return self._keys[0].value
        a = self._keys[j - 1]
        if j == len(self._keys) or t == a.time:
            return a.value
        b = self._keys[j]
        if b.mode == "hold":
            return a.value
        x = (t - a.time) / (b.time - a.time)
        if b.mode == "smooth":
            x = x * x * (3 - 2 * x)
        elif b.mode == "settle":
            x = expm1(-4 * x) / expm1(-4)
        # Convex evaluation keeps finite bounded values, including opposite signs.
        result = (1 - x) * a.value + x * b.value
        if not isfinite(result):
            raise ArithmeticError("nonfinite interpolation")
        return min(max(result, min(a.value, b.value)), max(a.value, b.value))
