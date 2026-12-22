
import io
import base64
import datetime as dt

import streamlit as st
import pandas as pd
import altair as alt

from google.genai import types

import db
import ai
import finance as F


# ==========================================
# THEME
# ==========================================

M = "#800F2F"
S = "#FFF5E9"


def rs(x):
    return f"₹{x:,.0f}"


# ==========================================
# PROFILE-BASED EXPENSE CATEGORIES
# ==========================================

PROFILE_CATEGORIES = {
    "Student": [
        "Education",
        "Food",
        "Travel",
        "Entertainment",
        "Subscriptions",
        "Shopping",
        "Healthcare",
        "Personal Care",
        "Other"
    ],

    "Working / Business Professional": [
        "Rent",
        "Groceries",
        "Transport",
        "Utilities",
        "Investments",
        "Dining",
        "Shopping",
        "Healthcare",
        "Subscriptions",
        "Other"
    ],

    "Home Maker": [
        "Groceries",
        "Household",
        "Utilities",
        "Healthcare",
        "Family",
        "Education",
        "Shopping",
        "Personal Care",
        "Other"
    ]
}


def get_categories(u):
    profile = u.get("profile", "Not Selected")

    return PROFILE_CATEGORIES.get(
        profile,
        F.CATS
    )


# ==========================================
# CHARTS
# ==========================================

def chart(s, kind="bar"):

    if s.empty:
        return st.info(
            "No data available. Add transactions first."
        )

    d = s.rename("Amount").rename_axis(
        "Item"
    ).reset_index()

    palette = [
        "#800F2F",
        "#C08A45",
        "#789477",
        "#D58A8A",
        "#A78BBA",
        "#D6A84B",
        "#668B9B",
        "#B66B4E"
    ]

    if kind == "bar":

        c = alt.Chart(d).mark_bar(
            cornerRadiusTopLeft=7,
            cornerRadiusTopRight=7
        ).encode(
            x=alt.X(
                "Item:N",
                title=None,
                sort=None
            ),
            y=alt.Y(
                "Amount:Q",
                title="Amount (₹)"
            ),
            color=alt.Color(
                "Item:N",
                scale=alt.Scale(range=palette),
                legend=None
            ),
            tooltip=[
                "Item",
                alt.Tooltip(
                    "Amount:Q",
                    format=",.2f"
                )
            ]
        )

    elif kind == "line":

        c = alt.Chart(d).mark_line(
            color=M,
            strokeWidth=3,
            point=alt.OverlayMarkDef(
                filled=True,
                color="#C08A45",
                size=90
            )
        ).encode(
            x=alt.X("Item:N", title=None),
            y=alt.Y(
                "Amount:Q",
                title="Amount (₹)"
            ),
            tooltip=[
                "Item",
                alt.Tooltip(
                    "Amount:Q",
                    format=",.2f"
                )
            ]
        )

    else:

        c = alt.Chart(d).mark_arc(
            innerRadius=65,
            outerRadius=120,
            cornerRadius=5
        ).encode(
            theta=alt.Theta("Amount:Q"),
            color=alt.Color(
                "Item:N",
                scale=alt.Scale(range=palette),
                legend=alt.Legend(
                    orient="right",
                    title=None
                )
            ),
            tooltip=[
                "Item",
                alt.Tooltip(
                    "Amount:Q",
                    format=",.2f"
                )
            ]
        )

    c = c.configure_view(
        stroke=None
    ).configure_axis(
        labelColor="#5B3440",
        titleColor=M,
        gridColor="#E8DCD2",
        domain=False,
        tickColor="#E8DCD2"
    ).configure(
        background=S
    )

    st.altair_chart(
        c,
        use_container_width=True,
        theme=None
    )


# ==========================================
# TABLE
# ==========================================

def table(d):

    if len(d):
        st.markdown(
            d.to_html(
                index=False,
                classes="t",
                escape=True
            ),
            unsafe_allow_html=True
        )
    else:
        st.info("Records illa.")


# ==========================================
# FINANCIAL TOTALS
# ==========================================

def totals(u, df):

    inc = df[df.type == "income"].amount.sum()
    exp = df[df.type == "expense"].amount.sum()

    return (
        inc,
        exp,
        u["opening"] + inc - exp
    )


# ==========================================
# TRANSACTION FORM
# ==========================================

def txform(uid, key, u):

    categories = get_categories(u)

    with st.form(key, clear_on_submit=True):

        a, b = st.columns(2)

        d = a.date_input("Date")

        desc = b.text_input("Description")

        amt = a.number_input(
            "Amount",
            0.0
        )

        typ = b.selectbox(
            "Type",
            ["expense", "income"]
        )

        cat = a.selectbox(
            "Category",
            categories
        )

        m = b.selectbox(
            "Method",
            F.METHODS
        )

        if st.form_submit_button("Save transaction"):

            if amt > 0 and desc.strip():

                F.add(
                    uid,
                    d,
                    desc,
                    amt,
                    typ,
                    cat,
                    m
                )

                st.rerun()

            else:
                st.error(
                    "Description, amount rendum venum."
                )


# ==========================================
# HOME
# ==========================================

def home(u, df):

    inc, exp, bal = totals(u, df)

    saved = db.run(
        """
        SELECT COALESCE(SUM(saved), 0)
        FROM goals
        WHERE uid=?
        """,
        (u["id"],)
    )[0][0]

    st.caption(
        f"Your financial overview | {u.get('profile', 'User')}"
    )

    metrics = [
        ("Monthly salary", u["salary"]),
        ("Balance", bal),
        ("Income", inc),
        ("Expenses", exp),
        ("Goal savings", saved),
        ("Net savings", inc - exp)
    ]

    cols = st.columns(3)

    for i, (k, v) in enumerate(metrics):

        if i == 3:
            cols = st.columns(3)

        cols[i % 3].metric(
            k,
            rs(v)
        )

    e = df[df.type == "expense"]

    a, b = st.columns(2)

    a.metric(
        "Cash expenses",
        rs(e[e.method == "Cash"].amount.sum())
    )

    b.metric(
        "GPay/UPI expenses",
        rs(e[e.method == "GPay/UPI"].amount.sum())
    )

    with st.expander("Expenses details (click)"):

        table(
            e.drop(
                columns=["id", "type"],
                errors="ignore"
            )
        )

    st.subheader("Recent transactions")

    table(
        df.head(5).drop(
            columns="id",
            errors="ignore"
        )
    )

    st.subheader("Quick add")

    txform(
        u["id"],
        "quick",
        u
    )


# ==========================================
# AI ASSISTANT
# ==========================================

def assistant(u, df):

    uid = u["id"]

    categories = get_categories(u)

    if st.session_state.get(
        "chat_message_reset",
        False
    ):

        st.session_state["chat_message"] = ""

        st.session_state["chat_message_reset"] = False

    if "attachment_version" not in st.session_state:
        st.session_state.attachment_version = 0

    version = st.session_state.attachment_version

    robot = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         viewBox="0 0 100 100"
         fill="{S}" stroke="{M}" stroke-width="4">

        <path d="M50 22V8"/>
        <circle cx="50" cy="8" r="4"/>
        <rect x="18" y="22" width="64" height="44" rx="18"/>
        <circle cx="37" cy="44" r="6" fill="{M}"/>
        <circle cx="63" cy="44" r="6" fill="{M}"/>
        <rect x="32" y="70" width="36" height="22" rx="10"/>

    </svg>
    """

    with st.container(key="arthiq_chat_shell"):

        left, right = st.columns([5, 1])

        with left:

            st.markdown(
                f'<div class="robot"><img src="data:image/svg+xml;base64,'
                f'{base64.b64encode(robot.encode()).decode()}"></div>',
                unsafe_allow_html=True
            )

            st.subheader("ArthiQ AI")

            st.caption(
                "Your Personal Financial Assistant"
            )

        with right:

            if st.button(
                "New Chat",
                icon=":material/add:",
                use_container_width=True
            ):

                st.session_state.chat = None
                st.session_state.chat_message_reset = True

                st.rerun()

        chats = dict(db.run(
            """
            SELECT id, title
            FROM chats
            WHERE uid=?
            ORDER BY id DESC
            """,
            (uid,)
        ))

        ids = [None] + list(chats)

        cur = st.session_state.get("chat")

        cur = st.selectbox(
            "Conversation",
            ids,
            index=ids.index(cur) if cur in ids else 0,
            format_func=lambda i: chats.get(
                i,
                "New conversation"
            )
        )

        st.session_state.chat = cur

        hist = db.run(
            """
            SELECT role, text, at
            FROM msgs
            WHERE chat=?
            ORDER BY id
            """,
            (cur,)
        ) if cur else []

        if not hist:

            st.markdown(
                """
                <div style="text-align:center;padding:22px 8px;">
                    <h3>How can I help you today?</h3>
                    <p>Ask me about your expenses, savings and financial plans.</p>
                </div>
                """,
                unsafe_allow_html=True
            )

        for role, message, at in hist:

            with st.chat_message(
                "assistant" if role == "model" else "user"
            ):

                st.markdown(message)

                st.caption(at)

        if hist and hist[-1][0] == "model":

            if st.button(
                "Read answer aloud",
                icon=":material/volume_up:"
            ):

                try:

                    from gtts import gTTS

                    b = io.BytesIO()

                    lang = "ta" if any(
                        "\u0b80" <= c <= "\u0bff"
                        for c in hist[-1][1]
                    ) else "en"

                    gTTS(
                        hist[-1][1],
                        lang=lang
                    ).write_to_fp(b)

                    st.audio(
                        b.getvalue(),
                        format="audio/mp3"
                    )

                except Exception as ex:

                    st.error(
                        f"Voice reply error: {ex}"
                    )

        st.divider()

        plus, message_col, mic, send_col = st.columns(
            [0.65, 6, 0.75, 0.75],
            vertical_alignment="bottom"
        )

        up = None
        audio = None

        with plus:

            with st.popover(
                "",
                icon=":material/add:",
                help="Attach file"
            ):

                up = st.file_uploader(
                    "Choose a file",
                    type=["csv", "pdf", "txt", "md"],
                    key=f"chat_upload_{version}"
                )

        with message_col:

            q = st.text_input(
                "Message",
                placeholder="Ask ArthiQ AI...",
                label_visibility="collapsed",
                key="chat_message"
            )

        with mic:

            with st.popover(
                "",
                icon=":material/mic:",
                help="Record voice message"
            ):

                audio = st.audio_input(
                    "Record your message",
                    key=f"chat_audio_{version}"
                )

        with send_col:

            send = st.button(
                "",
                icon=":material/arrow_upward:",
                help="Send message",
                type="primary",
                use_container_width=True
            )

        if send:

            q = q.strip()

            if not q and not audio and not up:

                st.warning(
                    "Please enter a message or attach a file."
                )

                return

            parts = []

            if q:

                parts.append(
                    types.Part.from_text(text=q)
                )

            if audio:

                parts.append(
                    types.Part.from_bytes(
                        data=audio.getvalue(),
                        mime_type="audio/wav"
                    )
                )

                parts.append(
                    types.Part.from_text(
                        text=(
                            "Understand the attached voice message "
                            "and respond to the user's request."
                        )
                    )
                )

            if up:

                if up.name.lower().endswith(".pdf"):

                    parts.append(
                        types.Part.from_bytes(
                            data=up.getvalue(),
                            mime_type="application/pdf"
                        )
                    )

                else:

                    parts.append(
                        types.Part.from_text(
                            text=(
                                "Attached file:\n"
                                + up.getvalue().decode(
                                    "utf-8",
                                    "replace"
                                )[:30000]
                            )
                        )
                    )

            conv = [
                types.Content(
                    role=r,
                    parts=[
                        types.Part.from_text(text=t)
                    ]
                )
                for r, t, _ in hist[-20:]
            ] + [
                types.Content(
                    role="user",
                    parts=parts
                )
            ]

            inc, exp, bal = totals(u, df)

            sysm = (
                f"You are ArthiQ AI, a personal financial assistant. "
                f"User profile: {u.get('profile', 'Not Selected')}. "
                f"Relevant expense categories: {', '.join(categories)}. "
                f"Personalize financial suggestions according to this profile. "
                f"Reply in the user's preferred language: {u['lang']}. "
                f"Answer general questions normally. "
                f"Use the financial data below only for finance questions. "
                f"Never invent financial figures. "
                f"Today: {dt.date.today()}. "
                f"Monthly salary: {u['salary']}. "
                f"Balance: {bal}. "
                f"Income: {inc}. "
                f"Expenses: {exp}. "
                f"Recent transactions (max 200):\n"
                f"{df.head(200).to_csv(index=False)}"
            )

            try:

                with st.spinner(
                    "ArthiQ AI is thinking..."
                ):

                    ans = ai.ask(
                        conv,
                        sysm
                    )

            except Exception as ex:

                st.error(
                    f"Gemini error: {ex}"
                )

                return

            if not cur:

                cur = db.run(
                    """
                    INSERT INTO chats(uid, title)
                    VALUES(?, ?)
                    """,
                    (
                        uid,
                        q[:40] if q else "New attachment"
                    )
                )

                st.session_state.chat = cur

            user_message = q or (
                "Voice message"
                if audio
                else f"Attached file: {up.name}"
            )

            for role, message in [
                ("user", user_message),
                ("model", ans)
            ]:

                db.run(
                    """
                    INSERT INTO msgs(chat, role, text)
                    VALUES(?, ?, ?)
                    """,
                    (
                        cur,
                        role,
                        message
                    )
                )

            st.session_state.chat_message_reset = True

            st.session_state.attachment_version += 1

            st.rerun()


# ==========================================
# DASHBOARD
# ==========================================

def dashboard(u, df):

    e = df[df.type == "expense"].copy()

    inc, exp, _ = totals(u, df)

    st.subheader("Income vs expenses")

    chart(
        df.groupby("type").amount.sum()
    )

    st.subheader("Expense categories")

    chart(
        e.groupby("category").amount.sum()
    )

    d = pd.to_datetime(e.date)

    daily, weekly, monthly = st.tabs(
        ["Daily", "Weekly", "Monthly"]
    )

    with daily:

        chart(
            e.groupby(
                d.dt.strftime("%Y-%m-%d")
            ).amount.sum(),
            "line"
        )

    with weekly:

        chart(
            e.groupby(
                d.dt.strftime("%G-W%V")
            ).amount.sum(),
            "line"
        )

    with monthly:

        chart(
            e.groupby(
                d.dt.strftime("%Y-%m")
            ).amount.sum(),
            "line"
        )

    if inc:

        st.info(
            f"Savings rate: {(inc-exp)/inc:.0%}"
        )

    if not e.empty:

        st.info(
            "Highest expense category: "
            + str(
                e.groupby("category").amount.sum().idxmax()
            )
        )

    st.subheader("Budget progress (this month)")

    now = e[
        e.date.str[:7] == str(dt.date.today())[:7]
    ]

    for c, a in db.run(
        """
        SELECT category, amount
        FROM budgets
        WHERE uid=? AND amount>0
        """,
        (u["id"],)
    ):

        spent = now[now.category == c].amount.sum()

        st.progress(
            min(spent / a, 1.0),
            f"{c}: {rs(spent)} / {rs(a)}"
        )


# ==========================================
# TRANSACTIONS
# ==========================================

def transactions(u, df):

    uid = u["id"]

    categories = get_categories(u)

    with st.expander("Add transaction"):

        txform(
            uid,
            "add",
            u
        )

    a, b, c = st.columns(3)

    search = a.text_input("Search")

    cat = b.selectbox(
        "Category filter",
        ["All"] + categories
    )

    method = c.selectbox(
        "Method filter",
        ["All"] + F.METHODS
    )

    rng = st.date_input(
        "Date range",
        []
    )

    v = (
        df[
            df.description.str.contains(
                search,
                case=False,
                regex=False
            )
        ]
        if search else df
    )

    if cat != "All":

        v = v[v.category == cat]

    if method != "All":

        v = v[v.method == method]

    if len(rng) == 2:

        v = v[
            v.date.between(
                str(rng[0]),
                str(rng[1])
            )
        ]

    table(v)

    st.download_button(
        "Export CSV",
        v.to_csv(index=False),
        "transactions.csv"
    )

    if len(v):

        with st.expander("Edit / delete"):

            r = v.set_index("id")

            i = st.selectbox(
                "Transaction",
                r.index,
                format_func=lambda i: (
                    f"{r.date[i]} "
                    f"{r.description[i]} "
                    f"{r.amount[i]}"
                )
            )

            i = int(i)

            d = st.text_input(
                "New description",
                r.description[i],
                key=f"d{i}"
            )

            am = st.number_input(
                "New amount",
                0.01,
                value=float(r.amount[i]),
                key=f"a{i}"
            )

            current_category = r.category[i]

            category_index = (
                categories.index(current_category)
                if current_category in categories
                else 0
            )

            ca = st.selectbox(
                "New category",
                categories,
                index=category_index,
                key=f"c{i}"
            )

            if st.button("Update"):

                db.run(
                    """
                    UPDATE tx
                    SET description=?, amount=?, category=?
                    WHERE id=? AND uid=?
                    """,
                    (
                        d,
                        am,
                        ca,
                        i,
                        uid
                    )
                )

                st.rerun()

            if st.button("Delete"):

                db.run(
                    "DELETE FROM tx WHERE id=? AND uid=?",
                    (i, uid)
                )

                st.rerun()

    f = st.file_uploader(
        "Import CSV (date YYYY-MM-DD, description, amount, type)",
        type="csv"
    )

    if f and st.button("Import"):

        try:

            st.success(
                f"{F.import_csv(uid, f, categories)} new rows imported."
            )

        except Exception as ex:

            st.error(str(ex))


# ==========================================
# BILLS & REMINDERS
# ==========================================

def bills(u, df):

    uid = u["id"]

    with st.form(
        "bill",
        clear_on_submit=True
    ):

        n = st.text_input("Bill name")

        a = st.number_input(
            "Amount",
            0.0
        )

        d = st.date_input("Due date")

        if st.form_submit_button("Add bill"):

            if n.strip() and a > 0:

                db.run(
                    """
                    INSERT INTO bills(uid, name, amount, due)
                    VALUES(?, ?, ?, ?)
                    """,
                    (
                        uid,
                        n,
                        a,
                        str(d)
                    )
                )

                st.rerun()

    today = dt.date.today()

    soon = str(
        today + dt.timedelta(days=7)
    )

    for i, n, a, d, p in db.run(
        """
        SELECT id, name, amount, due, paid
        FROM bills
        WHERE uid=?
        ORDER BY paid, due
        """,
        (uid,)
    ):

        state = (
            "Completed"
            if p
            else "Overdue"
            if d < str(today)
            else "Upcoming (7 days)"
            if d <= soon
            else "Pending"
        )

        x, y = st.columns([4, 1])

        x.write(
            f"**{n}** | {rs(a)} | {d} | {state}"
        )

        if not p and y.button(
            "Mark paid",
            key=f"p{i}"
        ):

            F.pay_bill(uid, i)

            st.rerun()


# ==========================================
# SAVINGS GOALS
# ==========================================

def goals(u, df):

    uid = u["id"]

    with st.form(
        "goal",
        clear_on_submit=True
    ):

        n = st.text_input("Goal name")

        t = st.number_input(
            "Target",
            0.0
        )

        s = st.number_input(
            "Already saved",
            0.0
        )

        d = st.date_input(
            "Deadline",
            dt.date.today() + dt.timedelta(days=90)
        )

        if st.form_submit_button("Create goal"):

            if n.strip() and t > 0:

                db.run(
                    """
                    INSERT INTO goals(
                        uid, name, target, saved, deadline
                    )
                    VALUES(?, ?, ?, ?, ?)
                    """,
                    (
                        uid,
                        n,
                        t,
                        s,
                        str(d)
                    )
                )

                st.rerun()

    prediction = F.predict(df)

    for i, n, t, s, d in db.run(
        """
        SELECT id, name, target, saved, deadline
        FROM goals
        WHERE uid=?
        """,
        (uid,)
    ):

        st.subheader(n)

        st.progress(
            min(s / t, 1.0),
            f"{rs(s)} / {rs(t)} by {d}"
        )

        if s >= t:

            st.success("Goal completed!")

            continue

        day, wk, mo = F.need(
            t,
            s,
            d
        )

        st.write(
            f"Save {rs(day)}/day, "
            f"{rs(wk)}/week, "
            f"{rs(mo)}/month."
        )

        if prediction is not None:

            spare = u["salary"] - prediction.sum()

            if mo > spare:

                st.warning(
                    f"Maasam {rs(mo-spare)} selavu korakkanum."
                )

        amt = st.number_input(
            "Contribution",
            0.0,
            key=f"g{i}"
        )

        if st.button(
            "Add contribution",
            key=f"b{i}"
        ) and amt > 0:

            db.run(
                """
                UPDATE goals
                SET saved=saved+?
                WHERE id=? AND uid=?
                """,
                (
                    amt,
                    i,
                    uid
                )
            )

            st.rerun()


# ==========================================
# PREDICTIONS
# ==========================================

def predictions(u, df):

    p = F.predict(df)

    if p is None:

        return st.info(
            "Prediction-ku kuraindhadhu 2 mudindha maasa expense data venum."
        )

    st.metric(
        "Next month expense (estimate)",
        rs(p.sum())
    )

    st.metric(
        "Expected savings (estimate)",
        rs(u["salary"] - p.sum())
    )

    st.caption(
        "Kadaisi 3 (illana 2) mudindha, "
        "expense irukura maasangalin average."
    )

    chart(p)

    e = df[df.type == "expense"]

    st.subheader("History")

    chart(
        e.groupby(
            e.date.str[:7]
        ).amount.sum(),
        "line"
    )


# ==========================================
# INCOME SIMULATOR
# ==========================================

def simulator(u, df):

    sal = st.number_input(
        "Current salary",
        0.0,
        value=float(u["salary"])
    )

    pct = st.slider(
        "Salary increase %",
        0,
        100,
        10
    )

    extra = st.number_input(
        "Additional monthly income",
        0.0
    )

    new = sal * (1 + pct / 100) + extra

    st.metric(
        "Simulated monthly income",
        rs(new),
        rs(new - sal),
        delta_color="off"
    )

    st.metric(
        "Extra savings if expenses stay same",
        rs(new - sal)
    )

    chart(
        pd.Series({
            "Current": sal,
            "Simulated": new
        })
    )



# ==========================================
# SETTINGS
# ==========================================

def settings(u, df):

    uid = u["id"]

    categories = get_categories(u)

    st.subheader("Personal profile")

    profiles = [
        "Student",
        "Working / Business Professional",
        "Home Maker"
    ]

    current_profile = u.get("profile", "Not Selected")

    if current_profile not in profiles:
        current_profile = "Student"

    st.caption(
        "Choose your profile to personalize your financial dashboard."
    )

    with st.form("set"):

        profile = st.selectbox(
            "Select your profile",
            profiles,
            index=profiles.index(current_profile)
        )

        st.divider()

        st.subheader("Financial details")

        sal = st.number_input(
            "Monthly salary",
            0.0,
            value=float(u["salary"])
        )

        op = st.number_input(
            "Opening balance",
            value=float(u["opening"])
        )

        lang = st.selectbox(
            "Language",
            ["English", "Tamil"],
            index=int(u["lang"] == "Tamil")
        )

        old = dict(
            db.run(
                """
                SELECT category, amount
                FROM budgets
                WHERE uid=?
                """,
                (uid,)
            )
        )

        st.subheader("Monthly category budgets")

        budgets = {}

        for c in categories:

            budgets[c] = st.number_input(
                f"{c} budget",
                0.0,
                value=float(old.get(c, 0)),
                key=f"budget_{uid}_{c}"
            )

        if st.form_submit_button("Save settings"):

            db.run(
                """
                UPDATE users
                SET profile=?, salary=?, opening=?, lang=?
                WHERE id=?
                """,
                (
                    profile,
                    sal,
                    op,
                    lang,
                    uid
                )
            )

            for c, a in budgets.items():

                db.run(
                    """
                    INSERT OR REPLACE INTO budgets
                    VALUES(?, ?, ?)
                    """,
                    (
                        uid,
                        c,
                        a
                    )
                )

            st.success("Profile and settings saved successfully!")

            st.rerun()

    st.caption(
        f"Signed in as {u['name']}"
    )

