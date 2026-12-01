import pytest
from tools.native_restart_prefix import join_native_prefix

def test_native_join_preserves_values_and_exact_absolute_clock():
    a='# Probe 0 (1 2 3)\n0 100\n.001 200\n.002 300\n.003 999\n'
    b='# Probe 0 (1 2 3)\n.002 300\n.0025 400\n.003 500\n.004 600\n'
    assert join_native_prefix([(a,None,.002),(b,.002,.003)])=='# Probe 0 (1 2 3)\n0 100\n.001 200\n.002 300\n.0025 400\n.003 500\n'

def test_native_join_refuses_to_interpolate_missing_checkpoint():
    with pytest.raises(ValueError,match='missing_exact_checkpoint'):
        join_native_prefix([('0 1\n.0019 3\n',None,.002)])
