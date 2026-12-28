import pytest
from ai.chatbot import answer
from ai.query_engine import validate_sql
from utils.data_loader import clean_data, load_data, make_tables, apply_filters

@pytest.fixture(scope="module")
def data():
    raw=load_data(); d,_=clean_data(raw); return d,raw

def test_content_mix_percentages(data):
    d,_=data;r=answer("Compare Movies and TV Shows",d)
    assert r["image"] and "6,131" in r["text"] and "2,676" in r["text"] and "69.6%" in r["text"] and "3,455" in r["text"]
    assert "Interpretation" in r["text"]

def test_ranking_and_maturity(data):
    d,_=data;r=answer("Which country has the most titles?",d)
    assert r["table"].iloc[0,0]=="United States" and "multi" not in r["text"].lower()[:10]
    assert "multiple" in r["text"] and r["image"]
    r=answer("Show distribution by rating",d); assert "maturity" in r["text"].lower()

def test_unique_categories(data):
    d,_=data; tabs=make_tables(d)
    for q, expected in [("How many distinct countries?",tabs["countries"].country.nunique()),("How many distinct genres?",tabs["genres"].genre.nunique())]:
        r=answer(q,d)
        assert int(r["table"].iloc[0,0])==expected

def test_country_comparison(data):
    d,_=data;r=answer("Compare India and United States",d)
    assert set(r["table"].country)=={"India","United States"}

def test_full_histogram(data):
    d,_=data;r=answer("Show a histogram of movie durations",d)
    assert r["image"].startswith(b"\x89PNG")
    assert "6,131 valid observations" in r["text"] and "98 minutes" in r["text"]

def test_quality_questions(data):
    d,raw=data;r=answer("Show missing values",d,raw=raw)
    assert r["table"].iloc[0]["column"]=="director"
    assert int(r["table"].iloc[0]["missing"])==2634 and r["image"]

def test_followup_chart(data):
    d,_=data;r=answer("Compare Movies and TV Shows",d)
    again=answer("Change this to a pie chart",d,previous_result=r)
    assert again["table"].equals(r["table"]) and again["image"].startswith(b"\x89PNG") and "Chart updated" in again["text"]

def test_unsafe_join():
    with pytest.raises(ValueError):validate_sql("SELECT * FROM netflix n JOIN countries c ON n.show_id=n.show_id")


def test_question_specific_histogram(data):
    d,_=data
    sub=apply_filters(d,["Movie"],countries=["India"])
    r=answer("Show a histogram of movie durations in India",d)
    assert f"{sub.movie_minutes.notna().sum():,} valid observations" in r["text"]

def test_ordered_year_labels_not_thousands(data):
    d,_=data;r=answer("Show titles added by year",d)
    assert "2019" in r["text"] and "2,019" not in r["text"]

def test_unsupported_metric_never_reaches_provider(data,monkeypatch):
    from ai import llm_provider
    monkeypatch.setattr(llm_provider,"plan",lambda *a:pytest.fail("Should not send unsupported metric to Gemini"))
    r=answer("Which title is most popular by viewership?",data[0],key="test",mode="gemini")
    assert r["table"] is None and "does not contain" in r["text"]
