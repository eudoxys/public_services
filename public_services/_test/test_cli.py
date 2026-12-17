"""Fast tests of the package import and command line interface"""

import pytest

import public_services
from public_services.cli import main

def test_version():
    """The package reports a version string"""
    assert isinstance(public_services.__version__,str) and public_services.__version__

@pytest.mark.parametrize("option",["--help","--version"])
def test_info_options(option,capsys):
    """`--help` and `--version` print to stdout and exit with code 0"""
    with pytest.raises(SystemExit) as err:
        main([option])
    assert err.value.code == 0
    assert capsys.readouterr().out

def test_bad_command():
    """An unknown command exits with a nonzero code"""
    with pytest.raises(SystemExit) as err:
        main(["no-such-command"])
    assert err.value.code != 0

def test_annual(capsys):
    """`annual` prints one county's categories"""
    assert main(["annual","-S","CA","-C","Alameda","-c","retail"]) == 0
    out = capsys.readouterr().out
    assert "streetlight_GWh" in out and "conveyance_wholesale_GWh" not in out

def test_print(tmp_path):
    """`print` writes the hourly CSV for a year with group and sector columns"""
    path = tmp_path / "out.csv"
    assert main(["print","-S","CA","-C","Alameda","-Y","2020","-g","-s","-o",str(path)]) == 0
    text = path.read_text().splitlines()
    assert len(text) == 8785 and "elec_water_MW" in text[0] and "elec_transportation_MW" in text[0]

def test_print_requires_county(capsys):
    """`print` without a county fails with a message"""
    assert main(["print","-S","CA"]) == 1
    assert "requires" in capsys.readouterr().err
