"""
utils/ui.py - small reusable Streamlit helpers so every page looks consistent.
"""
import pandas as pd
import streamlit as st

CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] {font-family: 'Inter', sans-serif;}
    #MainMenu, footer {visibility: hidden;}
    .block-container {padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1280px;}

    /* headings */
    h1 {color: #1E1B4B; font-weight: 700; letter-spacing: -0.02em;}
    h2, h3 {color: #312E81; font-weight: 600;}

    /* metric cards */
    [data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stMetric"]) {
        background: #FFFFFF; border: 1px solid #E2E8F0 !important; border-radius: 14px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06); transition: transform .15s, box-shadow .15s;
    }
    [data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stMetric"]):hover {
        transform: translateY(-2px); box-shadow: 0 8px 20px rgba(79, 70, 229, 0.12);
    }
    [data-testid="stMetricLabel"] {color: #64748B; font-weight: 500;}
    [data-testid="stMetricValue"] {color: #4F46E5; font-weight: 700;}

    /* sidebar */
    [data-testid="stSidebar"] {background: #1E1B4B; border-right: none;}
    [data-testid="stSidebar"] * {color: #E0E7FF;}
    [data-testid="stSidebar"] a[data-testid="stSidebarNavLink"] {border-radius: 10px; margin: 2px 8px;}
    [data-testid="stSidebar"] a[data-testid="stSidebarNavLink"]:hover {background: rgba(255,255,255,0.10);}
    [data-testid="stSidebar"] a[aria-current="page"] {background: #4F46E5;}
    [data-testid="stSidebar"] hr {border-color: rgba(255,255,255,0.15);}
    [data-testid="stSidebar"] .stButton > button {
        background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.25); color: #FFFFFF;
    }
    [data-testid="stSidebar"] .stButton > button:hover {background: #EF4444; border-color: #EF4444;}

    /* buttons, inputs, tables */
    .stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
        border-radius: 10px; font-weight: 600; padding: 0.45rem 1.1rem; transition: all .15s;
    }
    .stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"] {
        background: linear-gradient(135deg, #4F46E5, #7C3AED); border: none; color: #fff;
    }
    .stButton > button[kind="primary"]:hover {box-shadow: 0 6px 16px rgba(79,70,229,.35); transform: translateY(-1px);}
    .stTextInput input, .stNumberInput input, .stTextArea textarea, [data-baseweb="select"] > div {border-radius: 10px;}
    [data-testid="stDataFrame"] {border: 1px solid #E2E8F0; border-radius: 12px; overflow: hidden;}
    [data-baseweb="tab-list"] {gap: 6px;}
    [data-baseweb="tab"] {border-radius: 8px 8px 0 0; font-weight: 600;}

    /* page header banner */
    .page-banner {background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%); color: #fff;
                  padding: 1.2rem 1.6rem; border-radius: 16px; margin-bottom: 1.2rem;
                  box-shadow: 0 8px 24px rgba(79,70,229,.25);}
    .page-banner h1 {color: #fff; margin: 0; font-size: 1.7rem;}
    .page-banner p {margin: .2rem 0 0; color: #E0E7FF; font-size: .95rem;}

    /* login */
    .login-hero {text-align: center; margin-bottom: 1rem;}
    .login-hero h1 {margin-bottom: 0;}
    .login-hero p {color: #64748B; margin-top: .2rem;}
    [data-testid="stForm"] {background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px;
                            padding: 1.5rem; box-shadow: 0 10px 30px rgba(15,23,42,.08);}

    /* notices */
    .notice-card {border-left: 6px solid #94A3B8; background: #FFFFFF; padding: 0.8rem 1.1rem;
                  border-radius: 10px; margin-bottom: 0.7rem; color: #0F172A;
                  box-shadow: 0 1px 3px rgba(15,23,42,.06);}
    .notice-Urgent {border-left-color: #DC2626; background: #FEF2F2;}
    .notice-Important {border-left-color: #F59E0B; background: #FFFBEB;}
    .notice-Normal {border-left-color: #4F46E5; background: #EEF2FF;}
    .notice-card small {color: #475569;}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title, subtitle=""):
    sub = f"<p>{_escape(subtitle)}</p>" if subtitle else ""
    st.markdown(f'<div class="page-banner"><h1>{_escape(title)}</h1>{sub}</div>', unsafe_allow_html=True)


# ---- charts (Altair ships with Streamlit, so no new package is needed) -----
PALETTE = ["#4F46E5", "#7C3AED", "#06B6D4", "#10B981", "#F59E0B", "#EF4444"]


def bar_chart(rows, x, y, y_title="", height=300):
    """Rounded, coloured bar chart from a list of dicts."""
    import altair as alt
    df = to_dataframe(rows)
    chart = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color=PALETTE[0])
        .encode(
            x=alt.X(f"{x}:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y(f"{y}:Q", title=y_title or None),
            tooltip=[x, y],
        )
        .properties(height=height)
    )
    st.altair_chart(chart, use_container_width=True)


def line_chart(rows, x, y, y_title="", height=300):
    """Smooth line chart with points from a list of dicts."""
    import altair as alt
    df = to_dataframe(rows)
    chart = (
        alt.Chart(df)
        .mark_line(point=True, interpolate="monotone", color=PALETTE[1], strokeWidth=3)
        .encode(x=alt.X(f"{x}:N", title=None, sort=None), y=alt.Y(f"{y}:Q", title=y_title or None), tooltip=[x, y])
        .properties(height=height)
    )
    st.altair_chart(chart, use_container_width=True)


# ---- messages that survive st.rerun() ---------------------------------
def flash(message, kind="success"):
    """Remember a message and show it after the next rerun. kind: success|error|warning|info"""
    st.session_state["_flash"] = (kind, message)


def show_flash():
    item = st.session_state.pop("_flash", None)
    if item:
        kind, message = item
        getattr(st, kind)(message)


# ---- widgets ------------------------------------------------------------
def metric_card(label, value, help_text=None):
    with st.container(border=True):
        st.metric(label, value, help=help_text)


def to_dataframe(rows):
    return rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)


def show_table(rows, columns=None, empty_message="No records found."):
    """
    Show a list of dicts (or a DataFrame) as a table.
    columns = {"db_column": "Nice Label", ...} chooses, orders and renames the columns.
    Returns the DataFrame that was displayed (handy for CSV download).
    """
    df = to_dataframe(rows)
    if df.empty:
        st.info(empty_message)
        return df
    if columns:
        df = df[list(columns)].rename(columns=columns)
    st.dataframe(df, hide_index=True)
    return df


def db_error_message(err):
    """Turn a MySQL error into a message a student can understand."""
    errno = getattr(err, "errno", None)
    if errno == 1062:
        return "That value already exists (roll number, email, code, username or name must be unique)."
    if errno in (1451, 1217):
        return "Cannot delete: other records (students, faculty, subjects...) still depend on this item."
    if errno == 1452:
        return "Invalid reference: the selected department / subject / faculty does not exist."
    return f"Database error: {err}"


def pct(value, digits=1):
    """Format a percentage or show a dash when there is no data."""
    return "-" if value is None else f"{value:.{digits}f}%"


def render_notice(notice, show_status=False):
    """Draw one notice as a coloured card."""
    created = notice["created_at"]
    stamp = created.strftime("%d %b %Y, %I:%M %p") if hasattr(created, "strftime") else str(created)
    draft = " &nbsp;·&nbsp; <b>DRAFT (not visible to students)</b>" if show_status and not notice["is_published"] else ""
    title = _escape(notice["title"])
    body = _escape(notice["description"]).replace("\n", "<br>")
    st.markdown(
        f"""<div class="notice-card notice-{notice['priority']}">
        <b>{title}</b> &nbsp;<small>[{notice['priority']}]</small><br>
        {body}<br>
        <small>Posted by {_escape(notice['author'])} · {stamp}{draft}</small></div>""",
        unsafe_allow_html=True,
    )


def _escape(text):
    """Escape HTML so notice text typed by users cannot inject markup."""
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def pick_subject(subjects, key_prefix):
    """
    Three linked dropdowns: Department -> Semester -> Subject.
    `subjects` is a list from queries.get_subjects(). Returns the chosen subject dict.
    """
    dept_names = sorted({s["department"] for s in subjects})
    cols = st.columns(3)
    dept = cols[0].selectbox("Department", dept_names, key=f"{key_prefix}_dept")
    semesters = sorted({s["semester"] for s in subjects if s["department"] == dept})
    sem = cols[1].selectbox("Semester", semesters, key=f"{key_prefix}_sem")
    options = {
        f"{s['subject_code']} - {s['subject_name']}": s
        for s in subjects if s["department"] == dept and s["semester"] == sem
    }
    label = cols[2].selectbox("Subject", list(options), key=f"{key_prefix}_subject")
    return options[label]


def dept_map(departments):
    """{'Computer Science & Engineering': 1, ...} for dropdowns."""
    return {d["dept_name"]: d["department_id"] for d in departments}


def confirm_delete(label, key, on_confirm):
    """
    Two-step delete: the user must tick a box AND press the red button.
    `on_confirm` is a function that performs the deletion.
    """
    sure = st.checkbox(f"Yes, I am sure I want to delete {label}. This cannot be undone.", key=f"{key}_sure")
    if st.button("🗑️ Delete", key=f"{key}_btn", type="primary", disabled=not sure):
        on_confirm()
