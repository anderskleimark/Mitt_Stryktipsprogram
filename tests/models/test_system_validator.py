from types import SimpleNamespace

from misc.system_validator import SystemValidator


def test_spike_limit_accounts_for_mathematical_cover():
    validator = SystemValidator()
    validator.set_system(SimpleNamespace(full_covers=6, half_covers=5))
    validator.set_mathematical_value(13, True)
    validator.set_frame_value(13, '1X2')
    validator.set_frame_value(1, '1')
    assert validator.validate_frame_values()
    validator.set_frame_value(2, '2')
    assert not validator.validate_frame_values()


def test_short_mathematical_list_is_padded_with_booleans():
    validator = SystemValidator()
    validator.update_mathematical_values([True])
    assert validator.math_values == [True] + [False] * 12
    assert validator.get_fixed_allowed() == 12
