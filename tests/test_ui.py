import pytest
from streamlit.testing.v1 import AppTest
from pathlib import Path
from modules.dashboard import PAGES

APP=Path(__file__).resolve().parents[1]/"app.py"

@pytest.mark.parametrize("page",PAGES)
def test_each_page(page):
    at=AppTest.from_file(str(APP),default_timeout=90).run()
    at.radio(key="page").set_value(page).run()
    assert not at.exception, [x.message for x in at.exception]

def test_chat_and_filter():
    at=AppTest.from_file(str(APP),default_timeout=90).run()
    at.multiselect(key="filters_type").set_value(["Movie"]).run()
    at.chat_input[0].set_value("How many titles?").run()
    assert not at.exception
    assert at.session_state["messages"][0]["answer"]["table"].iloc[0,0]==6131
