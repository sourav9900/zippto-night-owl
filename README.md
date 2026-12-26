# Zippto Night Owl: are late-night orders making money?

**Answer:** No. -Rs 21.52 contribution per night order since launch (day: +Rs 97.17).

- Report: https://drive.google.com/file/d/10Xbssf_hMRg5p90a2PtwDTAl0breLxgF/view?usp=sharing
- Live dashboard: https://zippto-night-owl-crbktprsquct5c576pq3l4.streamlit.app/

## Run
    pip install -r requirements.txt
    python run.py          # build database, clean (SQL), answer 12 questions
    python analysis.py     # economics, experiment, bonus
    python make_report.py  # PDFs
    streamlit run app.py
