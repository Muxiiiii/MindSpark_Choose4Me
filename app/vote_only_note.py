"""Results-page line: how many friends only voted, without a reason.

Used by streamlit_app.result_view with ONE line, right after the vote bar:

    vote_only_note.show(comments)
"""
from __future__ import annotations

import streamlit as st

from core.schemas import Comment


def show(comments: list[Comment]) -> None:
    from core import vote_only  # imported here so code edits show up after a browser refresh

    line = vote_only.note(comments)
    if line:
        st.caption(line)
