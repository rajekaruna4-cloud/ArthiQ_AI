
from pathlib import Path
from html import escape

import streamlit as st
import db
import auth
import views
import finance


# ==========================================
# PAGE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="ArthiQ AI | Personal Finance",
    page_icon="ðŸ“ˆ",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

db.init()
if not db.run("SELECT 1 FROM users WHERE name='demo'"):
    import seed


# ==========================================
# LOAD CSS
# ==========================================

CSS_PATH = BASE_DIR / "styles.css"

if CSS_PATH.exists():
    with open(CSS_PATH, "r", encoding="utf-8") as file:
        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True
        )


# ==========================================
# LOGIN / REGISTER
# ==========================================

if "uid" not in st.session_state:

    st.markdown("""
        <style>
        [data-testid="stMainBlockContainer"] {
            max-width: 1100px;
            padding-top: 5rem;
        }

        .login-heading {
            text-align: center;
            color: #800F2F;
            font-family: "Times New Roman", serif;
            font-size: 38px;
            font-weight: bold;
            margin-bottom: 5px;
        }

        .login-subtitle {
            text-align: center;
            color: #806B68;
            font-size: 16px;
            margin-bottom: 25px;
        }

        div[data-testid="stVerticalBlockBorderWrapper"] {
            border: 1px solid #E8D8CC;
            border-radius: 18px;
            background: #FFF5E9;
            padding: 28px;
            box-shadow: 0 8px 28px rgba(80, 30, 40, 0.09);
        }
        </style>
    """, unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.5, 1])

    with center:

        with st.container(border=True):

            st.markdown(
                '<div class="login-heading">ArthiQ AI</div>'
                '<div class="login-subtitle">'
                'Your Personal Financial Assistant'
                '</div>',
                unsafe_allow_html=True
            )

            mode = st.radio(
                "Account",
                ["Login", "Register"],
                horizontal=True
            )

            profile = None

            if mode == "Register":

                profile = st.selectbox(
                    "Choose your profile",
                    [
                        "Student",
                        "Working / Business Professional",
                        "Home Maker"
                    ]
                )

            n = st.text_input(
                "Username",
                placeholder="Enter your username"
            )

            p = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password"
            )

            if st.button(
                mode,
                type="primary",
                use_container_width=True
            ):

                if not n.strip() or not p:
                    st.warning(
                        "Please enter username and password."
                    )

                elif mode == "Register":

                    err = auth.register(n, p, profile)

                    if err:
                        st.error(err)

                    else:
                        st.success(
                            "Registration successful! Please login."
                        )

                else:

                    user_id = auth.login(n, p)

                    if user_id:

                        st.session_state.uid = user_id
                        st.session_state.current_page = "Home"

                        st.rerun()

                    else:
                        st.error(
                            "Username or password is incorrect."
                        )

    st.stop()


# ==========================================
# LOAD USER DETAILS
# ==========================================

uid = st.session_state.uid

r = db.run(
    """
    SELECT
        id,
        name,
        salary,
        opening,
        lang,
        profile
    FROM users
    WHERE id=?
    """,
    (uid,)
)

if not r:

    st.session_state.clear()
    st.rerun()


u = dict(zip(
    [
        "id",
        "name",
        "salary",
        "opening",
        "lang",
        "profile"
    ],
    r[0]
))

if not u.get("profile"):
    u["profile"] = "Not Selected"


# ==========================================
# SIDEBAR BRAND / LOGO
# ==========================================

logo_path = BASE_DIR / "logo.jpg"

if logo_path.exists():
    st.sidebar.markdown(
        """
        <div style="
            width:100%;
            display:flex;
            justify-content:center;
            align-items:center;
            margin:10px 0 5px 0;
        ">
        """,
        unsafe_allow_html=True
    )

  # Logo
if logo_path.exists():
    left, center, right = st.sidebar.columns([1, 2, 1])

    with center:
        st.image(str(logo_path), width=130)

# App title
st.sidebar.markdown(
    "<h1 style='color:#F2C879; font-size:36px; "
    "font-weight:900; text-align:center;'>ArthiQ AI</h1>",
    unsafe_allow_html=True
)

# Tagline
st.sidebar.markdown(
    "<p style='color:#FFF5E9; font-size:17px; "
    "font-weight:600; text-align:center;'>"
    "Smart Finance. Better Life.</p>",
    unsafe_allow_html=True
)

# ==========================================
# NAVIGATION
# ==========================================

PAGES = {
    "Home": (
        ":material/home:",
        views.home
    ),

    "AI Assistant": (
        ":material/psychology:",
        views.assistant
    ),

    "Dashboard": (
        ":material/dashboard:",
        views.dashboard
    ),

    "Transactions": (
        ":material/payments:",
        views.transactions
    ),

    "Bills & Reminders": (
        ":material/notifications_active:",
        views.bills
    ),

    "Savings Goals": (
        ":material/savings:",
        views.goals
    ),

    "Predictions": (
        ":material/monitoring:",
        views.predictions
    ),

    "Income Simulator": (
        ":material/calculate:",
        views.simulator
    ),

    "Settings": (
        ":material/settings:",
        views.settings
    )
}


if st.session_state.get("current_page") not in PAGES:
    st.session_state.current_page = "Home"


for name, (icon, function) in PAGES.items():

    if st.sidebar.button(
        name,
        icon=icon,
        key=f"nav_{name}",
        type=(
            "primary"
            if st.session_state.current_page == name
            else "secondary"
        ),
        use_container_width=True
    ):

        st.session_state.current_page = name
        st.rerun()


# ==========================================
# LOGOUT
# ==========================================

st.sidebar.divider()

if st.sidebar.button(
    "Logout",
    icon=":material/logout:",
    key="logout",
    use_container_width=True
):

    st.session_state.clear()
    st.rerun()


# ==========================================
# DISPLAY SELECTED PAGE
# ==========================================

page = st.session_state.current_page

st.title(page)

PAGES[page][1](
    u,
    finance.frame(uid)
)

