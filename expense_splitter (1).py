import streamlit as st
import pandas as pd
from datetime import date
from itertools import combinations

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="RoomSplit 🏠",
    page_icon="🏠",
    layout="wide",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] { font-family: 'Sora', sans-serif; }

/* ── hero ── */
.hero {
    background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
    border-radius: 20px;
    padding: 2.5rem 2rem 2rem;
    margin-bottom: 2rem;
    text-align: center;
    color: white;
}
.hero h1 { font-size: 2.6rem; font-weight: 700; margin: 0 0 .3rem; letter-spacing: -1px; }
.hero p  { font-size: 1.05rem; opacity: .75; margin: 0; }

/* ── cards ── */
.card {
    background: #ffffff;
    border: 1.5px solid #e8eaf0;
    border-radius: 16px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 1rem;
    box-shadow: 0 2px 12px rgba(0,0,0,.05);
}

/* ── settlement items ── */
.settle-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #f0fdf4;
    border: 1.5px solid #bbf7d0;
    border-radius: 12px;
    padding: .8rem 1.2rem;
    margin-bottom: .6rem;
    font-family: 'DM Mono', monospace;
    color: #0f172a;
}
.settle-row span { color: #0f172a; }
.settle-row strong { color: #0f172a; }
.settle-row .amount { color: #16a34a; font-weight: 600; font-size: 1.05rem; }
.settle-row .arrow  { color: #16a34a; font-size: 1.3rem; }

/* ── balanced badge ── */
.balanced {
    background: #ecfdf5;
    border: 1.5px solid #6ee7b7;
    border-radius: 12px;
    padding: 1rem;
    text-align: center;
    color: #059669;
    font-weight: 600;
    font-size: 1.1rem;
}

/* ── metric tweaks ── */
[data-testid="metric-container"] {
    background: #f8f9ff;
    border: 1.5px solid #e0e4ff;
    border-radius: 14px;
    padding: .8rem 1rem;
}

/* ── table ── */
.dataframe { border-radius: 10px !important; overflow: hidden; }

/* ── sidebar ── */
section[data-testid="stSidebar"] { background: #0f2027; }
section[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
section[data-testid="stSidebar"] .stTextInput input,
section[data-testid="stSidebar"] .stSelectbox select,
section[data-testid="stSidebar"] .stNumberInput input {
    background: #1e3a4a !important;
    border-color: #2c5364 !important;
    color: #e2e8f0 !important;
}

button[kind="primary"] {
    background: linear-gradient(135deg, #0f2027, #2c5364) !important;
    border: none !important;
    border-radius: 10px !important;
    color: white !important;
    font-family: 'Sora', sans-serif !important;
    font-weight: 600 !important;
}
</style>
""", unsafe_allow_html=True)

# ── Session state init ────────────────────────────────────────────────────────
if "roommates" not in st.session_state:
    st.session_state.roommates = []
if "expenses" not in st.session_state:
    st.session_state.expenses = []   # list of dicts

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>🏠 RoomSplit</h1>
  <p>Track shared expenses & settle up fairly with your roommates</p>
</div>
""", unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
# SIDEBAR – manage roommates
# ═════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 👥 Roommates")

    new_name = st.text_input("Add roommate name", placeholder="e.g. Aryan")
    if st.button("➕ Add", use_container_width=True):
        name = new_name.strip().title()
        if not name:
            st.error("Name cannot be empty.")
        elif name in st.session_state.roommates:
            st.warning(f"{name} is already added.")
        else:
            st.session_state.roommates.append(name)
            st.success(f"Added {name}!")

    if st.session_state.roommates:
        st.markdown("**Current roommates:**")
        for r in st.session_state.roommates:
            col1, col2 = st.columns([4, 1])
            col1.markdown(f"• {r}")
            if col2.button("✕", key=f"del_{r}"):
                st.session_state.roommates.remove(r)
                st.rerun()

    st.divider()
    st.markdown("## 🗑️ Danger Zone")
    if st.button("Clear ALL data", use_container_width=True):
        st.session_state.roommates = []
        st.session_state.expenses = []
        st.rerun()

# ═════════════════════════════════════════════════════════════════════════════
# MAIN AREA
# ═════════════════════════════════════════════════════════════════════════════
roommates = st.session_state.roommates

if not roommates:
    st.info("👈 Start by adding at least **2 roommates** in the sidebar.")
    st.stop()

tab_add, tab_expenses, tab_settle = st.tabs(["➕ Add Expense", "📋 All Expenses", "💸 Settle Up"])

# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 – Add expense
# ─────────────────────────────────────────────────────────────────────────────
with tab_add:
    st.subheader("Record a new expense")

    col1, col2 = st.columns(2)
    with col1:
        desc = st.text_input("Description", placeholder="e.g. Groceries, Electricity bill…")
        amount = st.number_input("Amount (₹)", min_value=0.0, step=10.0, format="%.2f")
        exp_date = st.date_input("Date", value=date.today())

    with col2:
        paid_by = st.selectbox("Paid by", roommates)

        split_type = st.radio("Split type", ["Equal among all", "Custom split"])

        split_among = roommates  # default
        custom_shares: dict = {}

        if split_type == "Equal among all":
            split_among = roommates
        else:
            split_among = st.multiselect("Split among", roommates, default=roommates)
            if split_among:
                st.markdown("**Enter each person's share (₹):**")
                total_custom = 0.0
                for person in split_among:
                    share = st.number_input(f"{person}", min_value=0.0, step=1.0,
                                            key=f"share_{person}", format="%.2f")
                    custom_shares[person] = share
                    total_custom += share
                if amount > 0 and abs(total_custom - amount) > 0.01:
                    st.warning(f"Shares sum ₹{total_custom:.2f} ≠ amount ₹{amount:.2f}")

    if st.button("✅ Add Expense", use_container_width=True, type="primary"):
        if not desc.strip():
            st.error("Please enter a description.")
        elif amount <= 0:
            st.error("Amount must be greater than zero.")
        elif not split_among:
            st.error("Select at least one person to split with.")
        elif split_type == "Custom split":
            total_c = sum(custom_shares.values())
            if abs(total_c - amount) > 0.01:
                st.error(f"Custom shares (₹{total_c:.2f}) must equal the amount (₹{amount:.2f}).")
            else:
                st.session_state.expenses.append({
                    "desc": desc.strip(),
                    "amount": amount,
                    "paid_by": paid_by,
                    "split_type": "custom",
                    "split_among": split_among,
                    "custom_shares": custom_shares,
                    "date": str(exp_date),
                })
                st.success(f"Added: {desc.strip()} – ₹{amount:.2f}")
        else:
            st.session_state.expenses.append({
                "desc": desc.strip(),
                "amount": amount,
                "paid_by": paid_by,
                "split_type": "equal",
                "split_among": split_among,
                "custom_shares": {},
                "date": str(exp_date),
            })
            st.success(f"Added: {desc.strip()} – ₹{amount:.2f}")

# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 – All expenses
# ─────────────────────────────────────────────────────────────────────────────
with tab_expenses:
    expenses = st.session_state.expenses
    if not expenses:
        st.info("No expenses yet. Add one in the ➕ tab!")
    else:
        rows = []
        for i, e in enumerate(expenses):
            rows.append({
                "#": i + 1,
                "Date": e["date"],
                "Description": e["desc"],
                "Amount (₹)": f"₹ {e['amount']:.2f}",
                "Paid By": e["paid_by"],
                "Split": "Equal" if e["split_type"] == "equal" else "Custom",
                "Among": ", ".join(e["split_among"]),
            })
        df = pd.DataFrame(rows).set_index("#")
        st.dataframe(df, use_container_width=True)

        # summary metrics
        total = sum(e["amount"] for e in expenses)
        st.markdown("---")
        cols = st.columns(len(roommates) + 1)
        cols[0].metric("💰 Total Spent", f"₹ {total:.2f}")
        for i, r in enumerate(roommates):
            paid = sum(e["amount"] for e in expenses if e["paid_by"] == r)
            cols[i + 1].metric(f"{r} paid", f"₹ {paid:.2f}")

        # delete individual
        st.markdown("---")
        del_idx = st.number_input("Delete expense #", min_value=1,
                                  max_value=len(expenses), step=1, value=1)
        if st.button("🗑️ Delete selected expense"):
            st.session_state.expenses.pop(del_idx - 1)
            st.success("Deleted.")
            st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 – Settle Up
# ─────────────────────────────────────────────────────────────────────────────
with tab_settle:
    expenses = st.session_state.expenses
    if not expenses:
        st.info("Add some expenses first!")
    else:
        # ── build net balance dict ──────────────────────────────────────────
        # net[person] = how much they are OWED (positive) or OWE (negative)
        net = {r: 0.0 for r in roommates}

        for e in expenses:
            payer = e["paid_by"]
            amount = e["amount"]
            among = e["split_among"]

            if not among:
                continue

            if e["split_type"] == "equal":
                share = amount / len(among)
                for person in among:
                    if person in net:
                        net[person] -= share    # they owe this share
                net[payer] += amount            # payer gets full credit
            else:
                for person, s in e["custom_shares"].items():
                    if person in net:
                        net[person] -= s
                net[payer] += amount

        # ── display individual balances ─────────────────────────────────────
        st.subheader("📊 Individual Balances")
        bal_cols = st.columns(len(roommates))
        for i, r in enumerate(roommates):
            b = net.get(r, 0)
            label = "🟢 gets back" if b > 0 else ("🔴 owes" if b < 0 else "⚖️ settled")
            bal_cols[i].metric(r, f"₹ {abs(b):.2f}", delta=label)

        st.markdown("---")

        # ── minimum cash flow settlement ───────────────────────────────────
        st.subheader("💸 Who Pays Whom")

        creditors = {p: v for p, v in net.items() if v > 0.005}
        debtors   = {p: -v for p, v in net.items() if v < -0.005}

        transactions = []
        c_list = sorted(creditors.items(), key=lambda x: -x[1])
        d_list = sorted(debtors.items(),   key=lambda x: -x[1])
        c_list = list(c_list)
        d_list = list(d_list)

        ci, di = 0, 0
        while ci < len(c_list) and di < len(d_list):
            creditor, c_amt = c_list[ci]
            debtor,   d_amt = d_list[di]
            settle = min(c_amt, d_amt)
            transactions.append((debtor, creditor, settle))
            c_list[ci] = (creditor, c_amt - settle)
            d_list[di] = (debtor,   d_amt - settle)
            if c_list[ci][1] < 0.005: ci += 1
            if d_list[di][1] < 0.005: di += 1

        if not transactions:
            st.markdown('<div class="balanced">🎉 Everyone is already settled up!</div>',
                        unsafe_allow_html=True)
        else:
            for debtor, creditor, amt in transactions:
                st.markdown(f"""
                <div class="settle-row">
                  <span>💳 <strong>{debtor}</strong></span>
                  <span class="arrow">→</span>
                  <span>🏦 <strong>{creditor}</strong></span>
                  <span class="amount">₹ {amt:.2f}</span>
                </div>""", unsafe_allow_html=True)

        # ── per-person summary table ────────────────────────────────────────
        st.markdown("---")
        st.subheader("📋 Summary Table")
        summary_rows = []
        for r in roommates:
            paid    = sum(e["amount"] for e in expenses if e["paid_by"] == r)
            owed    = 0.0
            for e in expenses:
                if r in e["split_among"]:
                    if e["split_type"] == "equal":
                        owed += e["amount"] / len(e["split_among"])
                    else:
                        owed += e["custom_shares"].get(r, 0)
            balance = paid - owed
            summary_rows.append({
                "Roommate": r,
                "Total Paid (₹)": round(paid, 2),
                "Total Owed (₹)": round(owed, 2),
                "Net Balance (₹)": round(balance, 2),
                "Status": "Gets back" if balance > 0.01 else ("Owes" if balance < -0.01 else "Settled"),
            })
        st.dataframe(pd.DataFrame(summary_rows).set_index("Roommate"), use_container_width=True)
