from budget_animal.limits import LimitCrossing, LimitLevel, bar_fraction, limit_crossing, limit_level


def test_levels_around_eighty_percent_and_the_limit():
    assert limit_level(0, None) == LimitLevel.NONE
    assert limit_level(799, 1000) == LimitLevel.OK
    assert limit_level(800, 1000) == LimitLevel.NEAR
    assert limit_level(999, 1000) == LimitLevel.NEAR
    assert limit_level(1000, 1000) == LimitLevel.OVER
    assert limit_level(1001, 1000) == LimitLevel.OVER


def test_a_warning_fires_when_the_band_changes():
    assert limit_crossing(799, 800, 1000) == LimitCrossing.NEAR
    assert limit_crossing(800, 1000, 1000) == LimitCrossing.OVER
    assert limit_crossing(900, 950, 1000) is None
    assert limit_crossing(1000, 1100, 1000) is None
    assert limit_crossing(0, 50, None) is None


def test_the_bar_fills_and_then_caps():
    assert bar_fraction(4000, None) is None
    assert bar_fraction(4000, 8000) == 0.5
    assert bar_fraction(9000, 8000) == 1.0
