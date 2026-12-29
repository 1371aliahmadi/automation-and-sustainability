import numpy as np

from waiting_agent import config as c
from waiting_agent.detect import WaitDetector, find_waits


def run(kw, limit=2.0, floor=0.5):
    return find_waits(np.array(kw, float), np.ones(len(kw), bool), limit, floor)


def test_finds_a_flat_stretch():
    (w,) = run([4] * 20 + [1.1] * 40 + [4] * 20)
    assert (w.start, w.end) == (20, 60)
    assert w.alert == 20 + c.FLAT_MINUTES - 1


def test_ignores_work_off_and_low_power():
    assert run([4] * 200) == []
    assert run([0] * 200) == []
    assert run([0.4] * 200) == []        # already below the floor


def test_short_disturbance_is_bridged_but_a_long_one_is_not():
    assert len(run([1.1] * 30 + [3] * 2 + [1.1] * 30)) == 1
    assert len(run([1.1] * 30 + [3] * 9 + [1.1] * 30)) == 2


def test_detector_cannot_see_the_future():
    """The answer at minute t must be the same, whatever comes after t."""
    rng = np.random.default_rng(0)
    kw = np.repeat(rng.choice([1.1, 1.5, 4.0], 30), rng.integers(5, 40, 30))
    def answers(x):
        d = WaitDetector(2.0, 0.5)
        return [d.feed(v, True) for v in x]
    whole = answers(kw)
    for cut in (50, 200, 400):
        assert answers(kw[:cut]) == whole[:cut]
