"""A unit's competency sheet (ADR-023): proficiency earned on training grounds. Pure."""

from bench.competency import CompetencySheet, load_sheets, save_sheets


def test_a_fresh_unit_masters_nothing():
    sheet = CompetencySheet("soldat-1")
    assert sheet.proficiency_of("T1046") == 0.0
    assert not sheet.masters("T1046")
    assert sheet.mastered() == []


def test_training_raises_proficiency_toward_the_measured_score():
    sheet = CompetencySheet("soldat-1")
    # First training sets the proficiency to the measured score.
    assert sheet.train("T1046", 0.8) == 0.8
    # Repeated training moves it toward the latest score (exponential mean), bounded in [0,1].
    sheet.train("T1046", 1.0)
    assert 0.8 < sheet.proficiency_of("T1046") <= 1.0
    assert sheet.masters("T1046")  # now above the mastery threshold


def test_a_weak_method_stays_unmastered():
    sheet = CompetencySheet("recrue")
    for _ in range(5):
        sheet.train("T1213", 0.2)  # it keeps failing the training ground
    assert sheet.proficiency_of("T1213") < 0.7
    assert not sheet.masters("T1213")


def test_scores_are_clamped_to_the_unit_interval():
    sheet = CompetencySheet("soldat-1", {"T1078": 5.0, "T1110": -1.0})
    assert sheet.proficiency_of("T1078") == 1.0
    assert sheet.proficiency_of("T1110") == 0.0


def test_sheets_round_trip_through_jsonl(tmp_path):
    a = CompetencySheet("elite", {"T1046": 0.9, "T1213": 0.85})
    b = CompetencySheet("recrue", {"T1046": 0.3})
    path = tmp_path / "competency.jsonl"
    save_sheets(path, {"elite": a, "recrue": b})
    back = load_sheets(path)
    assert set(back) == {"elite", "recrue"}
    assert back["elite"].proficiency_of("T1213") == 0.85
    assert back["elite"].mastered() == ["T1046", "T1213"]


def test_a_unit_trains_on_the_playbook_and_its_competency_grows():
    from bench.competency import train_on_playbook

    sheet = CompetencySheet("recrue")
    playbook = [{"method": "T1110", "proficiency": 1.0, "terrain": "real"}]
    assert not sheet.masters("T1110")  # a recruit masters nothing yet
    train_on_playbook(sheet, playbook)
    assert sheet.proficiency_of("T1110") == 1.0  # trained to the graduated level
    assert sheet.masters("T1110")


def test_training_can_be_scoped_to_a_terrain():
    from bench.competency import train_on_playbook

    sheet = CompetencySheet("recrue")
    playbook = [
        {"method": "T1110", "proficiency": 1.0, "terrain": "real"},
        {"method": "T1046", "proficiency": 1.0, "terrain": "synthetic"},
    ]
    train_on_playbook(sheet, playbook, terrain="real")
    assert sheet.masters("T1110")
    assert not sheet.masters("T1046")  # the synthetic tactic was not trained
