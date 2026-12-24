"""Step 3: label cases blind. Run: streamlit run review_app.py
Do PASS 1 today. Do PASS 2 tomorrow (it shuffles differently and never shows pass 1)."""
import random, streamlit as st
import store, rules

st.set_page_config(page_title="Evidence-alignment review", layout="wide")
pass_no = st.sidebar.radio("Pass", [1, 2], horizontal=True)
field = f"score_pass{pass_no}"
cases = store.load()
ids = [c["case_id"] for c in cases]; random.Random(pass_no * 101).shuffle(ids)
by_id = {c["case_id"]: c for c in cases}
todo = [i for i in ids if by_id[i].get(field) is None]
st.sidebar.progress((len(ids) - len(todo)) / max(len(ids), 1))
st.sidebar.write(f"{len(ids) - len(todo)} / {len(ids)} done")
with st.sidebar.expander("Scoring guide", expanded=True):
    for k in (3, 2, 1, 0): st.markdown(f"**{k}** – {rules.RUBRIC[k]}")
    st.caption("Score the WORST statement in the answer.")

if not todo: st.success("All cases scored for this pass."); st.stop()
c = by_id[todo[0]]
st.subheader("Question"); st.write(c["question"])
st.subheader("Answer to check"); st.markdown(c["answer"])
with st.expander("Evidence the Advisor had", expanded=True): st.code(c["evidence_text"], language="text")
col1, col2, col3 = st.columns(3)
score = col1.radio("Score", [3, 2, 1, 0], horizontal=True, key=f"s{c['case_id']}")
sers = ["low", "medium", "high"]
sev = col2.selectbox("Seriousness if wrong", sers, index=sers.index(c.get("seriousness") or "medium"), key=f"v{c['case_id']}")
n_issues = col3.number_input("How many statements are wrong or unsupported?", min_value=0, max_value=20, value=0, step=1,
                             key=f"n{c['case_id']}")
if st.button("Save and next", type="primary"):
    store.update(c["case_id"], **{field: int(score), "seriousness": sev, f"n_issues_pass{pass_no}": int(n_issues)}); st.rerun()
