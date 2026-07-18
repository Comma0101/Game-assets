import pipeline


def test_package_has_version():
    assert isinstance(pipeline.__version__, str)
    assert pipeline.__version__
