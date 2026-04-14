from importlib import resources


def test_package_imports():
    import watermark_lab
    from watermark_lab.cli import scan
    from watermark_lab.scanner import card

    assert watermark_lab is not None
    assert scan is not None
    assert card is not None


def test_packaged_defaults_exist():
    defaults = resources.files("watermark_lab").joinpath("resources/defaults.yaml")
    assert defaults.is_file()
