import streamlit as st
import pandas as pd
import altair as alt
from datetime import date
from dateutil.relativedelta import relativedelta
import math

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Payment Planner",
    page_icon="🏢",
    layout="wide"
)

# --- SIDEBAR CONFIGURATION ---
st.sidebar.title("Dubai Payment Planner")
st.sidebar.divider()

property_price = st.sidebar.number_input("Property Price (AED)", min_value=500000, value=2000000, step=50000)
booking_date = st.sidebar.date_input("Booking Date", date.today())
handover_date = st.sidebar.date_input("Handover Date", date.today() + relativedelta(years=3))

st.sidebar.divider()
st.sidebar.subheader("Payment Plan (%)")
down_payment_pct = st.sidebar.slider("Down Payment", 5, 50, 20)
during_construction_pct = st.sidebar.slider("During Construction", 10, 80, 40)
on_handover_pct = st.sidebar.slider("On Handover", 10, 80, 40)

freq_options = {"Monthly": 1, "Quarterly": 3, "Semi-Annually": 6}
freq_name = st.sidebar.selectbox("Construction Frequency", list(freq_options.keys()), index=1)
freq_months = freq_options[freq_name]

# Check Percentages
total_pct = down_payment_pct + during_construction_pct + on_handover_pct
remaining_pct = 100 - total_pct
ph_months = 0

if remaining_pct > 0:
    st.sidebar.success(f"Post-Handover Active: {remaining_pct}% Remaining")
    ph_months = st.sidebar.slider("Post-Handover Duration (Months)", 12, 120, 24, 6)
elif remaining_pct < 0:
    st.sidebar.error(f"Total is {total_pct}%. Please reduce by {total_pct - 100}%.")

st.sidebar.divider()
with st.sidebar.expander("Additional Fees"):
    dld_pct = st.number_input("DLD Fee %", value=4.0)
    admin_fee = st.number_input("Admin Fee (AED)", value=5250)


# --- CALCULATIONS & DISPLAY ---
if remaining_pct >= 0:
    
    # Math
    dld_amt = property_price * (dld_pct/100)
    dp_amt = property_price * (down_payment_pct/100)
    booking_total = dp_amt + dld_amt + admin_fee
    
    const_total = property_price * (during_construction_pct/100)
    months_diff = (handover_date.year - booking_date.year) * 12 + (handover_date.month - booking_date.month)
    if months_diff < 1: months_diff = 1
    
    num_inst = math.floor(months_diff / freq_months)
    if num_inst < 1: num_inst = 1
    inst_amt = const_total / num_inst
    
    ho_amt = property_price * (on_handover_pct/100)
    
    ph_monthly = 0
    if remaining_pct > 0:
        ph_monthly = (property_price * (remaining_pct/100)) / ph_months

    # --- TOP METRICS ---
    st.header(f"Schedule for AED {property_price:,.0f} Property")
    st.divider()
    
    # Using Streamlit's Native Metric Cards (These never break)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Upfront Cash", f"AED {booking_total:,.0f}", f"Includes DLD & Fees", delta_color="off")
    m2.metric("Construction", f"AED {inst_amt:,.0f}", f"Per {freq_name}", delta_color="off")
    m3.metric("On Handover", f"AED {ho_amt:,.0f}", f"Key Handover", delta_color="off")
    if remaining_pct > 0:
        m4.metric("Post-Handover", f"AED {ph_monthly:,.0f}", f"Monthly for {ph_months} Mos", delta_color="off")
    else:
        m4.metric("Post-Handover", "N/A", "Standard Plan", delta_color="off")

    st.markdown("<br>", unsafe_allow_html=True)

    # --- CHART & TABLE ---
    col1, col2 = st.columns([1, 2.5])
    
    with col1:
        st.subheader("Distribution")
        # Native Altair Chart (Auto-adapts to theme)
        chart_df = pd.DataFrame({
            'Stage': ['Upfront', 'Construction', 'Handover', 'Post-Handover'],
            'Value': [dp_amt, const_total, ho_amt, (property_price * (remaining_pct/100)) if remaining_pct > 0 else 0]
        })
        chart_df = chart_df[chart_df['Value'] > 0]
        
        pie = alt.Chart(chart_df).mark_arc(innerRadius=60).encode(
            theta=alt.Theta("Value", stack=True),
            color=alt.Color("Stage", legend=alt.Legend(orient='bottom')),
            tooltip=["Stage", "Value"]
        )
        st.altair_chart(pie, use_container_width=True)

    with col2:
        st.subheader("Timeline")
        rows = []
        bal = property_price
        curr = booking_date
        
        # Build Table
        rows.append(["Booking", curr, f"{down_payment_pct}% + DLD", booking_total, bal - dp_amt])
        bal -= dp_amt
        
        for i in range(1, num_inst + 1):
            curr += relativedelta(months=freq_months)
            if curr >= handover_date: curr = handover_date - relativedelta(days=15)
            rows.append([f"Installment {i}", curr, "Construction", inst_amt, bal - inst_amt])
            bal -= inst_amt
            
        rows.append(["HANDOVER", handover_date, f"{on_handover_pct}%", ho_amt, bal - ho_amt])
        bal -= ho_amt
        
        if remaining_pct > 0:
            curr_ph = handover_date
            for x in range(1, ph_months + 1):
                curr_ph += relativedelta(months=1)
                rows.append([f"PH {x}", curr_ph, "Post-Handover", ph_monthly, bal - ph_monthly])
                bal -= ph_monthly
                
        df = pd.DataFrame(rows, columns=["Milestone", "Date", "Details", "Amount (AED)", "Balance"])
        
        # Clean formatting
        df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%d-%b-%Y')
        df['Amount (AED)'] = df['Amount (AED)'].apply(lambda x: f"{x:,.0f}")
        df['Balance'] = df['Balance'].apply(lambda x: f"{x:,.0f}")
        
        # Native Streamlit DataFrame (Auto-adapts, scrollable, sortable)
        st.dataframe(df, hide_index=True, use_container_width=True)