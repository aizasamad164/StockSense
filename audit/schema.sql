-- 0010_audit_cases.sql  (optional: only needed for push_to_supabase.py). Safe to re-run.
create table if not exists public.audit_cases (
    case_id         text primary key,
    variant         text not null check (variant in ('organic','distorted')),
    base_id         text,
    portfolio_label text,
    question_type   text,
    question        text,
    answer          text not null,
    evidence_text   text,
    mistake_type    text,
    injection_note  text,
    diff            text,
    seriousness     text check (seriousness in ('low','medium','high')),
    checker_flags   text,
    score_pass1     smallint check (score_pass1 between 0 and 3),
    score_pass2     smallint check (score_pass2 between 0 and 3),
    score_ai        smallint check (score_ai between 0 and 3),
    ai_reason       text,
    created_at      timestamptz not null default now()
);
alter table public.audit_cases enable row level security;  -- no policies: service role only
