import streamlit as st
import pandas as pd
import plotly.express as px

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Income Tax Calculator AY 2025-26",
    page_icon="💰",
    layout="wide"
)

# --- CUSTOM CSS FOR STYLING ---
st.markdown("""
<style>
    .big-font {
        font-size:20px !important;
        font-weight: bold;
    }
    .result-card {
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
    }
    .success {
        background-color: #d4edda;
        color: #155724;
    }
    .warning {
        background-color: #fff3cd;
        color: #856404;
    }
</style>
""", unsafe_allow_html=True)

# --- CONSTANTS FOR AY 2025-26 (FY 2024-25) ---
# Surcharge Limits
SURCHARGE_LIMIT_1 = 5000000   # 50 Lakhs
SURCHARGE_LIMIT_2 = 10000000  # 1 Crore
SURCHARGE_LIMIT_3 = 20000000  # 2 Crores
SURCHARGE_LIMIT_4 = 50000000  # 5 Crores

# --- HELPER FUNCTIONS ---

def calculate_old_regime_tax(taxable_income, age):
    """
    Calculates tax based on Old Regime Slabs for AY 2025-26.
    """
    tax = 0
    
    # Determine basic exemption limit based on age
    if age >= 80:
        exemption_limit = 500000
    elif age >= 60:
        exemption_limit = 300000
    else:
        exemption_limit = 250000
        
    # Slab Calculation
    remaining_income = taxable_income - exemption_limit
    
    if remaining_income <= 0:
        return 0
    
    # Slab: 2.5L/3L/5L to 5L @ 5%
    if age < 60:
        slab_5_percent = 250000 # 2.5L to 5L
    elif age >= 60 and age < 80:
        slab_5_percent = 200000 # 3L to 5L
    else:
        slab_5_percent = 0 # Super senior citizens have 0 tax up to 5L
        
    if remaining_income > 0:
        taxable_at_5 = min(remaining_income, slab_5_percent)
        tax += taxable_at_5 * 0.05
        remaining_income -= taxable_at_5
        
    # Slab: 5L to 10L @ 20%
    if remaining_income > 0:
        taxable_at_20 = min(remaining_income, 500000)
        tax += taxable_at_20 * 0.20
        remaining_income -= taxable_at_20
        
    # Slab: > 10L @ 30%
    if remaining_income > 0:
        tax += remaining_income * 0.30
        
    # Rebate u/s 87A (Old Regime): Max ₹12,500 if Income <= 5L
    if taxable_income <= 500000:
        tax = 0
        
    return tax

def calculate_new_regime_tax(taxable_income):
    """
    Calculates tax based on New Regime Slabs (Finance Act 2024) for AY 2025-26.
    Slabs:
    0-3L: Nil
    3-7L: 5%
    7-10L: 10%
    10-12L: 15%
    12-15L: 20%
    >15L: 30%
    """
    tax = 0
    
    # Income up to 3L is exempt
    remaining_income = taxable_income - 300000
    
    if remaining_income <= 0:
        return 0
        
    # 3L to 7L @ 5% (Range: 4L)
    if remaining_income > 0:
        taxable = min(remaining_income, 400000)
        tax += taxable * 0.05
        remaining_income -= taxable
        
    # 7L to 10L @ 10% (Range: 3L)
    if remaining_income > 0:
        taxable = min(remaining_income, 300000)
        tax += taxable * 0.10
        remaining_income -= taxable
        
    # 10L to 12L @ 15% (Range: 2L)
    if remaining_income > 0:
        taxable = min(remaining_income, 200000)
        tax += taxable * 0.15
        remaining_income -= taxable
        
    # 12L to 15L @ 20% (Range: 3L)
    if remaining_income > 0:
        taxable = min(remaining_income, 300000)
        tax += taxable * 0.20
        remaining_income -= taxable
        
    # > 15L @ 30%
    if remaining_income > 0:
        tax += remaining_income * 0.30
        
    # Rebate u/s 87A (New Regime): Tax is Nil if Income <= 7L
    # Note: Marginal relief for 87A (income slightly above 7L) is complex, 
    # for this basic app we stick to standard rebate rule.
    if taxable_income <= 700000:
        tax = 0
        
    return tax

def calculate_surcharge(tax, income, regime="new"):
    """
    Calculates surcharge based on income levels.
    """
    rate = 0
    if income > SURCHARGE_LIMIT_4: # > 5 Cr
        rate = 0.25 if regime == "new" else 0.37
    elif income > SURCHARGE_LIMIT_3: # > 2 Cr
        rate = 0.25
    elif income > SURCHARGE_LIMIT_2: # > 1 Cr
        rate = 0.15
    elif income > SURCHARGE_LIMIT_1: # > 50 L
        rate = 0.10
        
    return tax * rate

# --- MAIN APP UI ---

st.title("🇮🇳 Income Tax Calculator (AY 2025-26)")
st.caption("Updated with Finance Act (No. 2) 2024 changes | Compare Old vs. New Regime")

# Create two columns for layout
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("📝 Your Details")
    
    # Basic Details
    age = st.number_input("Age", min_value=18, max_value=100, value=30)
    is_salaried = st.checkbox("Salaried Employee / Pensioner?", value=True)
    
    st.markdown("---")
    st.markdown("### 💵 Income Sources")
    
    gross_salary = st.number_input("Gross Salary / Pension (Annual)", value=1200000, step=10000)
    other_income = st.number_input("Other Income (Interest, Rental, etc.)", value=0, step=5000)
    
    # We sum these up for Gross Total Income
    total_gross_income = gross_salary + other_income

    st.markdown("---")
    st.markdown("### 🛡️ Deductions (Old Regime Mostly)")
    
    # Standard Deduction Logic
    std_deduction_new = 75000 if is_salaried else 0
    std_deduction_old = 50000 if is_salaried else 0
    
    with st.expander("Enter Deductions (Section 80C, 80D, etc.)"):
        sec_80c = st.number_input("Section 80C (LIC, PPF, EPF, ELSS)", value=0, max_value=150000, help="Max Limit: ₹1.5 Lakhs")
        sec_80d = st.number_input("Section 80D (Health Insurance)", value=0)
        hra_exemption = st.number_input("HRA Exemption (Calculated)", value=0, help="Calculate your exempt HRA separately and enter the amount here.")
        nps_80ccd = st.number_input("NPS 80CCD(1B) (Self Contribution)", value=0, max_value=50000, help="Max Limit: ₹50,000 (Exclusive to Old Regime usually)")
        # NPS 80CCD(2) is allowed in NEW REGIME too
        nps_80ccd_2 = st.number_input("NPS 80CCD(2) (Employer Contribution)", value=0, help="Allowed in BOTH regimes. Up to 14% of Basic for Govt, 10% for others.")
        other_deductions = st.number_input("Other Deductions (80E, 80G, LTA)", value=0)

    # Total Deductions for Old Regime
    total_deductions_old = sec_80c + sec_80d + hra_exemption + nps_80ccd + nps_80ccd_2 + other_deductions + std_deduction_old
    
    # Total Deductions for New Regime
    # Only 80CCD(2) and Standard Deduction are majorly allowed
    total_deductions_new = std_deduction_new + nps_80ccd_2
    
    # Calculate Taxable Incomes
    taxable_income_old = max(0, total_gross_income - total_deductions_old)
    taxable_income_new = max(0, total_gross_income - total_deductions_new)

with col2:
    st.subheader("📊 Tax Calculation & Comparison")
    
    # --- CALCULATION ENGINE ---
    
    # 1. Tax Calculation
    tax_old = calculate_old_regime_tax(taxable_income_old, age)
    tax_new = calculate_new_regime_tax(taxable_income_new)
    
    # 2. Surcharge
    surcharge_old = calculate_surcharge(tax_old, taxable_income_old, "old")
    surcharge_new = calculate_surcharge(tax_new, taxable_income_new, "new")
    
    # 3. Cess (4%)
    cess_old = (tax_old + surcharge_old) * 0.04
    cess_new = (tax_new + surcharge_new) * 0.04
    
    # 4. Total Tax
    total_tax_old = tax_old + surcharge_old + cess_old
    total_tax_new = tax_new + surcharge_new + cess_new
    
    # --- DISPLAY RESULTS ---
    
    # Summary Metrics
    m1, m2, m3 = st.columns(3)
    m1.metric("Gross Income", f"₹ {total_gross_income:,.0f}")
    m2.metric("Taxable (Old)", f"₹ {taxable_income_old:,.0f}")
    m3.metric("Taxable (New)", f"₹ {taxable_income_new:,.0f}")
    
    st.write("### 🧾 Tax Liability Summary")
    
    results_data = {
        "Component": ["Base Tax", "Surcharge", "Health & Edu Cess (4%)", "<b>TOTAL TAX PAYABLE</b>"],
        "Old Regime (₹)": [
            f"{tax_old:,.0f}", 
            f"{surcharge_old:,.0f}", 
            f"{cess_old:,.0f}", 
            f"<b>{total_tax_old:,.0f}</b>"
        ],
        "New Regime (₹)": [
            f"{tax_new:,.0f}", 
            f"{surcharge_new:,.0f}", 
            f"{cess_new:,.0f}", 
            f"<b>{total_tax_new:,.0f}</b>"
        ]
    }
    
    df_results = pd.DataFrame(results_data)
    st.write(df_results.to_html(escape=False, index=False), unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Recommendation Logic
    diff = total_tax_old - total_tax_new
    
    if diff > 0:
        st.success(f"🎉 **Recommendation:** The **NEW REGIME** saves you **₹ {diff:,.0f}**!")
    elif diff < 0:
        st.warning(f"🎉 **Recommendation:** The **OLD REGIME** saves you **₹ {abs(diff):,.0f}**!")
    else:
        st.info("🤝 Both regimes result in the same tax liability.")
        
    # --- VISUALIZATION ---
    st.markdown("### 📈 Visual Comparison")
    
    chart_data = pd.DataFrame({
        'Regime': ['Old Regime', 'New Regime'],
        'Tax Payable': [total_tax_old, total_tax_new],
        'In Hand Salary': [total_gross_income - total_tax_old, total_gross_income - total_tax_new]
    })
    
    fig = px.bar(
        chart_data, 
        x='Regime', 
        y='Tax Payable', 
        color='Regime', 
        text_auto='.2s',
        title="Tax Liability Comparison",
        color_discrete_map={'Old Regime': '#FF9999', 'New Regime': '#99FF99'}
    )
    st.plotly_chart(fig, use_container_width=True)

# --- FOOTER ---
st.markdown("---")
st.caption("""
**Disclaimer:** This tool provides an estimate based on AY 2025-26 rules (Budget July 2024). 
It does not cover complex scenarios like Marginal Relief in detail, Capital Gains special rates, or Carry Forward Losses. 
Please consult a CA for official filing.
""")