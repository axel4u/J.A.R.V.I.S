from app.agents.registry import route_agent


def test_banglish_academic_routing():
    assert route_agent(
        "amar kalke exam ache, study plan banao"
    ) == "academic"


def test_hinglish_academic_routing():
    assert route_agent(
        "mujhe kal exam ke liye padhai plan chahiye"
    ) == "academic"


def test_banglish_developer_routing():
    assert route_agent(
        "amar project er code debug koro"
    ) == "developer"


def test_communication_routing():
    assert route_agent(
        "amar recruiter ke email likhe dao"
    ) == "communication"


def test_research_routing():
    assert route_agent(
        "ei topic ta niye research koro"
    ) == "research"


def test_monitoring_routing():
    assert route_agent(
        "update pele amake notify koro"
    ) == "monitoring"


def test_executive_routing():
    assert route_agent(
        "amar daily routine plan banao"
    ) == "executive"
