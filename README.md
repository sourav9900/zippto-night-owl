# Zippto Night Owl: are late-night orders making money?

**Answer:** No. -Rs 21.52 contribution per night order since launch (day: +Rs 97.17).

- Report: [outputs/report.pdf](outputs/report.pdf)
- CFO memo: [outputs/cfo_memo.pdf](outputs/cfo_memo.pdf)
- Answers and queries: [outputs/answers.md](outputs/answers.md)
- Live dashboard: ADD YOUR STREAMLIT LINK

## Run
    pip install -r requirements.txt
    python run.py          # build database, clean (SQL), answer 12 questions
    python analysis.py     # economics, experiment, bonus
    python make_report.py  # PDFs
    streamlit run app.py
