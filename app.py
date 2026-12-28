"""Run: python -m streamlit run app.py"""
from pathlib import Path
from io import BytesIO
from uuid import uuid4
import streamlit as st
from utils.data_loader import RAW_PATH,load_data,clean_data,make_tables,apply_filters
from modules.dashboard import PAGES,render
from ai.chatbot import answer
from ai.llm_provider import configured_key,configured_model
from ai import chat_history
import hashlib
import json

st.set_page_config(page_title="Netflix Insight | EDA Project",page_icon="🎬",layout="wide",initial_sidebar_state="expanded")
ROOT=Path(__file__).resolve().parent
st.markdown((ROOT/"assets/style.css").read_text(encoding="utf-8"),unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def get_dataset(content=None):
    raw=load_data(BytesIO(content) if content else RAW_PATH)
    clean,audit=clean_data(raw)
    return raw,clean,audit,make_tables(clean)

def init():
    for k,v in {"messages":[],"chat_token":uuid4().hex,"dataset_key":"","page":"Overview"}.items():
        if k not in st.session_state:st.session_state[k]=v
init()

with st.sidebar:
    st.markdown('<div class="brand">Catalogue research</div>',unsafe_allow_html=True)
    st.title("Netflix Insight")
    st.caption("EDA Project • BCA Semester VI")
    page=st.radio("Analysis modules",PAGES,key="page",label_visibility="collapsed")
    st.divider()
    st.markdown("#### Dataset")
    file=st.file_uploader("Replace with compatible CSV",type=["csv"],help="Must contain the 12 original Netflix dataset columns.")
    content=file.getvalue() if file else None
    source=file.name if file else "Kaggle · 2021 snapshot"
    dataset_key=hashlib.sha256(content).hexdigest() if content else "bundled"
    if st.session_state.dataset_key!=dataset_key:
        st.session_state.dataset_key=dataset_key
        st.session_state.messages=[]
        st.session_state.chat_token=uuid4().hex
        for key in ["filters_type","filters_year","filters_country","filters_genre","filters_rating"]:st.session_state.pop(key,None)
    try:raw,clean,audit,tables=get_dataset(content)
    except Exception as e:
        st.error("CSV could not be loaded. Check the required columns and data types.")
        st.stop()
    st.caption(f"{source} • {len(raw):,} records")
    if not file:st.markdown("[Original dataset ↗](https://www.kaggle.com/datasets/shivamb/netflix-shows)")
    st.download_button("Download original CSV",raw.to_csv(index=False).encode(),"netflix_original.csv","text/csv")
    st.divider()
    st.markdown("#### Dashboard filters")
    def options(s):return sorted(str(x) for x in s.dropna().unique())
    def reset_filters():
        for k in ["filters_type","filters_year","filters_country","filters_genre","filters_rating"]:st.session_state.pop(k,None)
    st.button("Reset filters",on_click=reset_filters,width="stretch")
    types=st.multiselect("Content type",options(clean.type),key="filters_type")
    valid=clean.release_year.dropna()
    if valid.empty:years=None
    elif valid.min()==valid.max():years=(int(valid.min()),int(valid.max()))
    else:years=st.slider("Release year",int(valid.min()),int(valid.max()),(int(valid.min()),int(valid.max())),key="filters_year")
    cs=st.multiselect("Countries",options(tables["countries"].country),key="filters_country")
    gs=st.multiselect("Genres",options(tables["genres"].genre),key="filters_genre")
    ratings=st.multiselect("Maturity ratings",options(clean.rating),key="filters_rating")
    d=apply_filters(clean,types,years,cs,gs,ratings)
    st.caption(f"{len(d):,} of {len(clean):,} selected titles")
    filter_signature=hashlib.sha256((dataset_key+"|"+"|".join(d.show_id.astype(str))).encode()).hexdigest()
    st.divider()
    st.markdown("#### Assistant settings")
    mode=st.radio("Assistant mode",["Offline analytics","Gemini AI"],
        key="assistant_mode",help="Gemini tries cloud AI, then falls back to offline tools.")
    key=""
    model=configured_model()
    if mode=="Gemini AI":
        key=st.text_input("Gemini API key",type="password",placeholder="Leave blank to use .env") or configured_key()
        model=st.text_input("Gemini model",value=model)
        st.caption("Gemini sends your question, schema, recent questions and up to 30 computed result rows to Google. Never enter private data or credentials in chat.")
        st.info("Automatic backup: Gemini → offline analytics.")
        if not key:st.warning("No Gemini key configured. The assistant will fall back to offline analytics.")
    persist=st.checkbox("Save chat locally (SQLite)",value=False,help="Optional. Store messages on this machine using a random restore code.")
    if persist:
        st.caption("Keep this restore code private:")
        st.code(st.session_state.chat_token)
        restore=st.text_input("Restore previous chat code")
        if st.button("Restore chat") and restore:
            if len(restore)==32 and all(c in "0123456789abcdef" for c in restore.lower()):
                msgs=chat_history.load(restore)
                if msgs:st.session_state.messages=msgs;st.session_state.chat_token=restore;st.rerun()
                else:st.warning("Chat code not found.")
            else:st.warning("Enter a valid 32-character restore code.")

st.markdown('<div class="hero"><div class="brand">Exploratory data analysis</div><h1>Netflix catalogue intelligence</h1><p>Explore genres, maturity ratings, geographic associations and content trends.</p></div>',unsafe_allow_html=True)
main,right=st.columns([2.0,1.35],gap="large")
with main:
    render(page,d,raw,clean,audit)
with right:
    with st.container(border=True):
        st.markdown("### ✦ AI data analyst")
        st.caption({"Gemini AI":"Gemini → offline","Offline analytics":"Offline · dataset tools"}[mode]+"  •  Active filters apply")
        if st.button("Clear chat",width="stretch"):
            if persist:chat_history.clear(st.session_state.chat_token)
            st.session_state.messages=[]
            st.rerun()
        thread=st.container(height=700,border=False)
        with thread:
            if not st.session_state.messages:
                st.markdown("Ask a question in natural language. I will calculate the answer, explain what it means, and provide the supporting table or chart. The selected dashboard filters apply to every calculation.")
            for i,m in enumerate(st.session_state.messages):
                a=m["answer"]
                with st.chat_message("user"):st.write(m["question"])
                with st.chat_message("assistant"):
                    st.caption(a.get("provider","Saved result")+" · "+m.get("scope","Saved result"))
                    st.markdown(a["text"])
                    if a.get("image"):
                        st.image(a["image"],width="stretch")
                        st.download_button("Save graph (PNG)",a["image"],f"analysis_chart_{i+1}.png","image/png",key=f"png_{i}")
                    if a.get("table") is not None:
                        with st.expander("Result data",expanded=len(a["table"])<=5):
                            st.dataframe(a["table"],hide_index=True,width="stretch",height=min(280,38+35*len(a["table"])))
                        st.download_button("Save table (CSV)",a["table"].to_csv(index=False).encode(),f"analysis_table_{i+1}.csv","text/csv",key=f"csv_{i}")
                    if a.get("sql"):
                        with st.expander("View executed SQL"):st.code(a["sql"],language="sql")
        question=None
        with st.expander("Try a question",expanded=not st.session_state.messages):
            for i,q in enumerate(["Compare Movies and TV Shows","Which country has the most titles?","Compare India and United States","Show a histogram of movie durations","Average movie duration","How many distinct genres?","Show titles added by year","Show missing values","Detect duration outliers","Business recommendations"]):
                if st.button(q,key=f"suggest_{i}",width="stretch"):question=q
        typed=st.chat_input("Ask about the dataset…",max_chars=1200)
        if typed:question=typed
        if question:
            previous=[m["question"] for m in st.session_state.messages]
            last=st.session_state.messages[-1] if st.session_state.messages else None
            previous_result=last["answer"] if last and last.get("filter_signature")==filter_signature else None
            scope=f"{source} · {len(d):,} selected titles · {page}"
            with st.spinner("Analyzing the dataset…"):
                a=answer(question,d,previous,key,model,mode={"Gemini AI":"gemini","Offline analytics":"offline"}[mode],raw=raw,previous_result=previous_result)
            message={"question":question,"answer":a,"scope":scope,"filter_signature":filter_signature}
            st.session_state.messages.append(message)
            if persist:chat_history.save(st.session_state.chat_token,len(st.session_state.messages)-1,message)
            st.rerun()
        if st.session_state.messages:
            log="\n\n".join("USER: "+m["question"]+"\nASSISTANT: "+m["answer"]["text"]+"\nProvider: "+m["answer"].get("provider","Saved result")+"\n"+m.get("scope","") for m in st.session_state.messages)
            st.download_button("Export chat transcript",log,"netflix_chat.txt","text/plain",width="stretch")
st.caption("Educational, independent analysis of a historical Netflix catalogue. Not affiliated with Netflix. Maturity classifications are not audience scores; catalogue counts are not viewing figures.")
