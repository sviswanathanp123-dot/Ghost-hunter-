# Tech
- Python 3.11, pandas, scikit-learn (IsolationForest), pytest
- No web server or UI in core. The UI is built separately by a teammate in Streamlit and calls `core.analyze.analyze()` directly.
- Tests: every rule has a pytest using the sample_data.csv of both apps
