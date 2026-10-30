from pathlib import Path

from streamlit.testing.v1 import AppTest

PAGE = Path(__file__).resolve().parents[1] / "app" / "pages" / "4_AHP_Priorities.py"


def test_moving_one_slider_keeps_the_other_judgements():
    # Streamlit maps a slider's label back to its value, so two positions with the same label
    # (e.g. "3" for both sides) made every other pair flip to the right criterion on rerun.
    at = AppTest.from_file(str(PAGE), default_timeout=60).run()
    before = {s.key: s.value for s in at.select_slider}
    at.select_slider(key="ahp_0_2").set_value(6).run()
    after = {s.key: s.value for s in at.select_slider}
    assert not at.exception
    assert after == {**before, "ahp_0_2": 6}
