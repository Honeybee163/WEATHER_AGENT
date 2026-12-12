def test_every_llm_failure_scenario_still_gives_alerts_and_report():
    from reports import fault_injection
    assert fault_injection.main() is True
