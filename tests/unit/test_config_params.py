from app.application.functions.config_params import ValidadorParametro


def test_run_validation_example_returns_expected_values():
    results = {
        "STRING": ValidadorParametro.validar("STRING", "demo"),
        "INT": ValidadorParametro.validar("INT", "42"),
        "LIST": ValidadorParametro.validar("LIST", "uno|dos|tres"),
    }

    assert results["STRING"] == "demo"
    assert results["INT"] == 42
    assert results["LIST"] == ["uno", "dos", "tres"]
