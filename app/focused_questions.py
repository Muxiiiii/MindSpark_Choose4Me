"""Results-page block: ask the shopper focused questions for must-haves that depend on them.

Used by streamlit_app.result_view with ONE line, placed just before the "Check before buying" box:

    result = focused_questions.render(brief, product, result, rkey)
"""
from __future__ import annotations

import streamlit as st

from core.schemas import Brief, DecisionResult, Product


def render(brief: Brief, product: Product, result: DecisionResult, rkey: str) -> DecisionResult:
    from core import clarify  # imported here so code edits show up after a browser refresh, like the rest of the app

    qkey, akey = f"fq_{rkey}", f"fq_answers_{rkey}"
    if qkey not in st.session_state:  # sort the not-stated must-haves once per analysis
        st.session_state[qkey] = clarify.make_questions(brief, result)
    questions = st.session_state[qkey]
    answers: dict[str, str] = st.session_state.setdefault(akey, {})

    open_ids = {c.must_have_id for c in result.checks if c.status == "not_stated"}
    ask = [q for q in questions if q.kind == "user" and q.must_have_id in open_ids
           and q.must_have_id not in answers]
    if ask:
        st.markdown("### A quick question for you")
        st.caption("The page can't settle these on its own. Answer and we'll check again.")
        with st.form(f"form_{qkey}"):
            typed = {q.must_have_id: st.text_input(q.question, key=f"{qkey}_{q.must_have_id}") for q in ask}
            if st.form_submit_button("Update my result", type="primary", use_container_width=True):
                typed = {k: v.strip() for k, v in typed.items() if v.strip()}
                if typed:
                    answers.update(typed)
                    with st.spinner("Checking again with your answer…"):
                        st.session_state[rkey] = clarify.apply_answers(brief, product, result, questions, typed)
                    st.rerun()
    return clarify.tidy_questions(brief, result, questions, answers)
