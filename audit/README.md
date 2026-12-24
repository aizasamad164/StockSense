# StockSense evidence-alignment audit toolkit

Everything runs from this folder. No Excel. Data lives in `data/cases.jsonl`.

## One-time setup
    pip install -r requirements.txt
    # PowerShell (Windows):
    $env:STOCKSENSE_URL="http://localhost:8000"
    $env:STOCKSENSE_TOKEN="<Bearer token from browser DevTools, or leave empty in demo mode>"
    $env:SUPABASE_URL="https://xxxx.supabase.co"
    $env:SUPABASE_SERVICE_KEY="<service role key>"     # never commit or share this
    $env:GROQ_API_KEY="<key>"                           # only for ai_review.py

## Run order
1. Start your StockSense backend.
2. `python generate.py`
   Creates the 10 new portfolios (edit them in config.py), asks the Advisor 3 questions on each,
   saves each answer plus its evidence. FIRST open generate.py and fix the 5 functions marked TODO
   to match your /docs request/response shapes. Re-running skips cases already saved.
3. `python make_cases.py`
   Runs the rule checker on the real answers, then makes ONE wrong version of each clean answer
   (9 mistake types, balanced). It prints the flagged real answers: read those yourself,
   they are findings about your own system.
4. `streamlit run review_app.py`   -> label every case blind (Pass 1). Next day: Pass 2.
5. `python ai_review.py`            -> optional AI second opinion (not independent human review).
6. `python stats.py`                -> every table for the report.
7. Optional: run schema.sql in Supabase, then `python push_to_supabase.py`.

## Claims to make / not make
Say: "pilot, one human reviewer across two passes plus an AI reviewer, synthetic injected errors."
Do not say: independent reviewers, real-world error rates, "detects hallucinations".
