import pytest
from app.core.wake import WakeGate

def test_disabled_default():
    assert not WakeGate().observe(1, 0)

def test_two_hits_and_one_shot():
    g = WakeGate()
    g.arm()
    assert not g.observe(.9, 0)
    assert g.observe(.9, .08)
    assert not g.armed
    assert not g.observe(1, 4)

def test_noise_resets_hits():
    g = WakeGate()
    g.arm()
    assert not g.observe(.9, 0)
    assert not g.observe(.1, .08)
    assert not g.observe(.9, .16)

def test_cooldown_and_disable():
    g = WakeGate()
    g.arm()
    g.observe(.9, 0)
    assert g.observe(.9, .08)
    g.arm()
    assert not g.observe(.9, 1)
    assert not g.observe(.9, 4)
    g.disarm()
    assert not g.observe(.9, 5)

@pytest.mark.parametrize("value", [.1, 1.1, float("nan")])
def test_invalid_threshold(value):
    with pytest.raises(ValueError):
        WakeGate(value)
