from tools.convert_a03_exact import convert


def test_exact_pressure_digits_and_raw_trigger_are_preserved(tmp_path):
    raw=tmp_path/'raw.txt';out=tmp_path/'out.csv'
    raw.write_text('Metadata\nTime\tPi02\tTriggr\ns\tBar\tV\n0\t0.1234567890123456789\t-5.01234567890123456789\n0.000002\t2\t0\n')
    before=raw.read_bytes();result=convert(raw,out)
    text=out.read_text()
    assert '12345.6789012345678900000' in text
    assert '-5.01234567890123456789' in text
    assert raw.read_bytes()==before and result['samples']==2
