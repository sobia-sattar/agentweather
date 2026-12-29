import numpy as np
import pytest

from agentweather.config import TARGETS
from agentweather.features import HISTORY_HOURS, Dataset
from agentweather.quality import prepare
from agentweather.training import splits


@pytest.mark.parametrize("target", list(TARGETS))
def test_no_feature_sees_the_future(raw, target):
    """Replace everything after the origin with garbage: features must not move."""
    t = 6000
    spoiled = raw.copy()
    spoiled.iloc[t + 1:] = np.random.default_rng(1).uniform(0, 100, spoiled.iloc[t + 1:].shape)
    clean, dirty = (Dataset.build(*prepare(x)[:2]) for x in (raw, spoiled))
    origin = np.array([t])
    a, names = clean.tensor(target, origin)
    b, _ = dirty.tensor(target, origin)
    np.testing.assert_array_equal(a, b)
    np.testing.assert_array_equal(clean.anchor(target, origin), dirty.anchor(target, origin))
    assert a.shape == (1, 24, len(names)) and len(set(names)) == len(names)


def test_truth_lines_up_with_horizon(data):
    o = np.array([500, 900])
    y = data.y("temperature", o)
    assert y[0, 0] == data.truth["temperature"].iloc[501] and y[1, 23] == data.truth["temperature"].iloc[924]


def test_splits_are_ordered_and_never_overlap(data):
    w = splits(data.index)
    used = {k: data.origins(*w[k]) for k in w}
    order = ["train", "validation", "test", "gate"]
    for a, b in zip(order, order[1:]):
        assert used[a].max() + 24 < used[b].min()        # last target hour of a precedes first origin of b
    assert used["train"].min() >= HISTORY_HOURS and used["gate"].max() + 24 <= len(data.index) - 1
