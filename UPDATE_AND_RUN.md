# Upgrade your existing working project safely

This update adds richer chat answers, improved chart formatting, quality/distribution tools, chart follow-ups, and a detailed walkthrough PDF. It preserves the previous analysis dataset, notebook outputs and dashboard modules.

**Do not overwrite or share your existing .env.** No actual Gemini API key is included in this ZIP.

1. Stop the old Streamlit server with Ctrl+C. Keep your old working project as a backup. Extract the new archive into a separate temporary folder.
2. Either open the extracted new EDA Project folder and copy your own .env into it privately, or copy the updated `app.py`, `ai/`, `tests/`, `scripts/`, `README.md`, `UPDATE_AND_RUN.md`, and `reports/` into your existing project; leave `.env`, `.venv`, `.venv313` and your local chat database untouched.
3. Your previously working Python 3.13 environment can be reused in the existing folder. In VS Code PowerShell, run:

```powershell
.\.venv313\Scripts\python.exe -m streamlit run app.py
```

If your verified working environment is named .venv instead, use that Python executable. For a fresh folder, create a Python 3.13 environment explicitly (`py -3.13 -m venv .venv313`), install `requirements.txt` with its Python, and run the command above. The build used Python 3.12; your local machine has to be tested separately. Do not reuse a moved virtual environment.

4. Open the local URL shown in the terminal in an ordinary browser. Keep the terminal running. Select the desired AI mode in Assistant settings. Gemini uses your own key; the deterministic tools work without a model.
5. Try `Compare Movies and TV Shows`, `Which country has the most titles?`, `Show a histogram of movie durations`, `Show missing values`, or `Compare India and United States`. After a comparison, ask `Change this to a pie chart` using the same dashboard filters. Multi-label category data uses a bar chart if pie would be misleading.

Model-based providers are not live-tested in this build. Your private LAN URL is not reachable from this execution workspace. The automated tests use the bundled data and simulated model responses.
