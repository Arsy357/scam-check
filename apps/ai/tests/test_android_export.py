from eval.export_android import CASES_FILE, RULES_FILE, cases_kotlin, rules_kotlin


def test_the_phone_has_the_same_rules():
    fix = "Run: python -m eval.export_android"
    assert RULES_FILE.read_text() == rules_kotlin(), fix
    assert CASES_FILE.read_text() == cases_kotlin(), fix
