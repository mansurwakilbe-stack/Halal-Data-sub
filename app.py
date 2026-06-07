import streamlit as st
import requests
import uuid
import sqlite3
from datetime import datetime
import re

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Halal Data Sub VTU Platform",
    page_icon="📱",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# --- INITIALIZATION ---
def init_db():
    """Initialize SQLite database with required tables"""
    conn = sqlite3.connect("datasub.db")
    c = conn.cursor()
    
    # Create users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        email TEXT UNIQUE,
        wallet_balance REAL,
        created_at TIMESTAMP
    )''')
    
    # Create transactions table
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id TEXT PRIMARY KEY,
        email TEXT,
        network TEXT,
        plan TEXT,
        phone TEXT,
        amount REAL,
        status TEXT,
        created_at TIMESTAMP
    )''')
    
    conn.commit()
    conn.close()

# Initialize database on app start
init_db()

# --- SESSION STATE ---
if "user_email" not in st.session_state:
    st.session_state.user_email = None
if "user_wallet" not in st.session_state:
    st.session_state.user_wallet = 0

# --- UTILITY FUNCTIONS ---
def validate_nigerian_phone(phone):
    """Validate Nigerian phone number format"""
    # Accept formats: 08031234567, +2348031234567, 2348031234567
    pattern = r'^(\+234|234|0)[789][01]\d{8}$'
    return re.match(pattern, phone) is not None

def get_user_wallet(email):
    """Get user's wallet balance from database"""
    conn = sqlite3.connect("datasub.db")
    c = conn.cursor()
    c.execute("SELECT wallet_balance FROM users WHERE email = ?", (email,))
    result = c.fetchone()
    conn.close()
    return result[0] if result else 0

def update_wallet(email, amount):
    """Update user's wallet balance"""
    conn = sqlite3.connect("datasub.db")
    c = conn.cursor()
    c.execute("UPDATE users SET wallet_balance = wallet_balance + ? WHERE email = ?", (amount, email))
    conn.commit()
    conn.close()

def save_transaction(email, network, plan, phone, amount, status):
    """Save transaction record to database"""
    conn = sqlite3.connect("datasub.db")
    c = conn.cursor()
    transaction_id = str(uuid.uuid4())[:15]
    c.execute('''INSERT INTO transactions 
                 (id, email, network, plan, phone, amount, status, created_at)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
              (transaction_id, email, network, plan, phone, amount, status, datetime.now()))
    conn.commit()
    conn.close()
    return transaction_id

def get_transactions(email):
    """Retrieve all transactions for a user"""
    conn = sqlite3.connect("datasub.db")
    c = conn.cursor()
    c.execute("SELECT * FROM transactions WHERE email = ? ORDER BY created_at DESC LIMIT 50", (email,))
    transactions = c.fetchall()
    conn.close()
    return transactions

def get_user_total_spent(email):
    """Calculate total amount spent by user"""
    conn = sqlite3.connect("datasub.db")
    c = conn.cursor()
    c.execute("SELECT SUM(amount) FROM transactions WHERE email = ? AND status = ?", (email, "success"))
    result = c.fetchone()
    conn.close()
    return result[0] if result and result[0] else 0

# --- AUTHENTICATION ---
def login():
    """Login/Registration page"""
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.title("🔐 Halal Data Sub")
        st.write("---")
        st.subheader("Login / Register")
        
        email = st.text_input(
            "Email Address:",
            placeholder="example@gmail.com",
            key="login_email"
        )
        
        if st.button("Continue", use_container_width=True, type="primary"):
            if not email or "@" not in email:
                st.error("❌ Please enter a valid email address.")
            else:
                conn = sqlite3.connect("datasub.db")
                c = conn.cursor()
                c.execute("SELECT wallet_balance FROM users WHERE email = ?", (email,))
                result = c.fetchone()
                
                if result:
                    # Existing user
                    st.session_state.user_email = email
                    st.session_state.user_wallet = result[0]
                    st.success("✅ Welcome back!")
                    st.rerun()
                else:
                    # New user - create account with ₦2,500 starter balance
                    c.execute("INSERT INTO users (email, wallet_balance, created_at) VALUES (?, ?, ?)",
                             (email, 2500.00, datetime.now()))
                    conn.commit()
                    st.session_state.user_email = email
                    st.session_state.user_wallet = 2500.00
                    st.success("✅ Account created! Starting balance: ₦2,500")
                    st.rerun()
                conn.close()
        
        st.write("---")
        st.caption("💡 Safe and secure. No password needed.")

# --- MAIN APP ---
def main_app():
    """Main application interface"""
    st.title("📱 Halal Data Sub VTU Portal")
    st.write("Purchase instant data bundles effortlessly.")
    
    # Top bar with logout
    col1, col2 = st.columns([4, 1])
    with col1:
        st.info(f"💳 Wallet Balance: **₦{st.session_state.user_wallet:,.2f}**")
    with col2:
        if st.button("🚪 Logout"):
            st.session_state.user_email = None
            st.session_state.user_wallet = 0
            st.rerun()
    
    st.write("---")
    
    # Main Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📲 Buy Data", "💰 Top-up Wallet", "📜 History", "👤 Profile"])
    
    # ===== TAB 1: BUY DATA =====
    with tab1:
        st.subheader("Purchase Data Bundle")
        
        # Network Selection
        network = st.selectbox(
            "Select Network:",
            ["MTN", "Airtel", "Glo", "9mobile"],
            key="network_select"
        )
        
        # Define plans for each network
        plans = {
            "MTN": {
                "MTN SME 1GB (30 Days) - ₦260": {"id": "mtn-sme-1gb", "price": 260},
                "MTN SME 2GB (30 Days) - ₦520": {"id": "mtn-sme-2gb", "price": 520},
                "MTN SME 5GB (30 Days) - ₦1,200": {"id": "mtn-sme-5gb", "price": 1200},
                "MTN CG 1GB (30 Days) - ₦500": {"id": "mtn-cg-1gb", "price": 500},
                "MTN CG 5GB (30 Days) - ₦1,350": {"id": "mtn-cg-5gb", "price": 1350}
            },
            "Airtel": {
                "Airtel CG 1GB (30 Days) - ₦250": {"id": "airtel-cg-1gb", "price": 250},
                "Airtel CG 2GB (30 Days) - ₦500": {"id": "airtel-cg-2gb", "price": 500},
                "Airtel CG 5GB (30 Days) - ₦1,200": {"id": "airtel-cg-5gb", "price": 1200},
                "Airtel Binge 1.5GB (24 Hrs) - ₦480": {"id": "airtel-binge-1.5", "price": 480}
            },
            "Glo": {
                "Glo 1GB (30 Days) - ₦230": {"id": "glo-1gb", "price": 230},
                "Glo 2GB (30 Days) - ₦460": {"id": "glo-2gb", "price": 460},
                "Glo 5GB (30 Days) - ₦1,100": {"id": "glo-5gb", "price": 1100}
            },
            "9mobile": {
                "9mobile 1GB (30 Days) - ₦220": {"id": "9m-1gb", "price": 220},
                "9mobile 2GB (30 Days) - ₦440": {"id": "9m-2gb", "price": 440},
                "9mobile 5GB (30 Days) - ₦1,050": {"id": "9m-5gb", "price": 1050}
            }
        }
        
        # Plan Selection
        selected_plan_label = st.selectbox(
            "Choose Data Plan:",
            list(plans[network].keys()),
            key="plan_select"
        )
        
        # Phone Number Input
        phone_number = st.text_input(
            "Recipient Phone Number:",
            placeholder="08031234567",
            key="phone_input"
        )
        
        # Get plan details
        plan_details = plans[network][selected_plan_label]
        purchase_price = plan_details["price"]
        variation_id = plan_details["id"]
        
        # Display purchase summary
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Data Plan", selected_plan_label.split(" - ")[0])
        with col2:
            st.metric("Price", f"₦{purchase_price:,.0f}")
        
        # Purchase Button
        if st.button("⚡ Purchase Data Now", use_container_width=True, type="primary"):
            # Validation
            if not phone_number:
                st.error("❌ Please enter a phone number.")
            elif not validate_nigerian_phone(phone_number):
                st.error("❌ Invalid Nigerian phone number format. Use format: 08031234567")
            elif st.session_state.user_wallet < purchase_price:
                st.error(f"❌ Insufficient balance. You need ₦{purchase_price}, but you have ₦{st.session_state.user_wallet:,.2f}")
            else:
                with st.spinner("🔄 Processing transaction..."):
                    try:
                        # Generate unique request ID
                        request_id = str(uuid.uuid4())[:15]
                        
                        # Prepare API payload (for real API integration)
                        api_payload = {
                            "request_id": request_id,
                            "service_id": network.lower(),
                            "variation_id": variation_id,
                            "phone": phone_number
                        }
                        
                        # In production, uncomment to use real API:
                        # api_headers = {
                        #     "Authorization": f"Bearer {st.secrets['vtu_api_key']}",
                        #     "Content-Type": "application/json"
                        # }
                        # response = requests.post(VTU_API_URL, json=api_payload, headers=api_headers, timeout=15)
                        
                        # For now, simulate successful transaction
                        update_wallet(st.session_state.user_email, -purchase_price)
                        transaction_id = save_transaction(
                            st.session_state.user_email,
                            network,
                            selected_plan_label,
                            phone_number,
                            purchase_price,
                            "success"
                        )
                        st.session_state.user_wallet -= purchase_price
                        
                        st.success(f"🎉 Success! ₦{purchase_price:,.0f} data credited to {phone_number}")
                        st.info(f"Transaction ID: {transaction_id}")
                        
                    except Exception as e:
                        st.error(f"❌ Transaction failed: {str(e)}")
    
    # ===== TAB 2: TOP-UP WALLET =====
    with tab2:
        st.subheader("💰 Top-up Your Wallet")
        
        # Quick amount buttons
        st.write("**Quick Top-up Options:**")
        col1, col2, col3, col4 = st.columns(4)
        
        quick_amounts = [1000, 2500, 5000, 10000]
        for i, amount in enumerate(quick_amounts):
            with [col1, col2, col3, col4][i]:
                if st.button(f"₦{amount:,}", use_container_width=True):
                    update_wallet(st.session_state.user_email, amount)
                    st.session_state.user_wallet += amount
                    st.success(f"✅ ₦{amount:,} added to wallet!")
                    st.rerun()
        
        st.write("---")
        
        # Custom amount
        st.write("**Custom Amount:**")
        custom_amount = st.number_input(
            "Enter amount (₦):",
            min_value=100,
            step=100,
            value=1000,
            key="custom_topup"
        )
        
        if st.button("Add to Wallet", use_container_width=True, type="primary"):
            update_wallet(st.session_state.user_email, custom_amount)
            st.session_state.user_wallet += custom_amount
            st.success(f"✅ ₦{custom_amount:,.2f} added to your wallet!")
            st.balloons()
            st.rerun()
        
        st.info("💡 In production, this would integrate with Paystack, Flutterwave, or other payment gateways.")
    
    # ===== TAB 3: TRANSACTION HISTORY =====
    with tab3:
        st.subheader("📜 Transaction History")
        
        transactions = get_transactions(st.session_state.user_email)
        
        if transactions:
            # Display statistics
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Transactions", len(transactions))
            with col2:
                total_spent = get_user_total_spent(st.session_state.user_email)
                st.metric("Total Spent", f"₦{total_spent:,.2f}")
            with col3:
                st.metric("Avg Transaction", f"₦{total_spent/len(transactions):,.2f}" if transactions else "₦0")
            
            st.write("---")
            
            # Display transactions
            st.write("**Recent Transactions:**")
            for tx in transactions:
                with st.container(border=True):
                    col1, col2, col3 = st.columns([2, 1, 1])
                    with col1:
                        st.write(f"**{tx[2]}** - {tx[3]}")
                        st.caption(f"📱 {tx[4]} | {tx[7]}")
                    with col2:
                        st.write(f"₦{tx[5]:,.0f}")
                    with col3:
                        status_emoji = "✅" if tx[6] == "success" else "❌"
                        st.write(f"{status_emoji} {tx[6].capitalize()}")
        else:
            st.info("📭 No transactions yet. Start by purchasing a data bundle!")
    
    # ===== TAB 4: PROFILE =====
    with tab4:
        st.subheader("👤 Profile Information")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Account Details:**")
            st.write(f"📧 Email: `{st.session_state.user_email}`")
            st.write(f"💳 Current Balance: ₦{st.session_state.user_wallet:,.2f}")
            
            total_spent = get_user_total_spent(st.session_state.user_email)
            st.write(f"💰 Total Spent: ₦{total_spent:,.2f}")
            
            num_transactions = len(get_transactions(st.session_state.user_email))
            st.write(f"📊 Total Purchases: {num_transactions}")
        
        with col2:
            st.write("**Quick Stats:**")
            st.metric("Wallet Balance", f"₦{st.session_state.user_wallet:,.2f}")
            st.metric("Lifetime Spent", f"₦{total_spent:,.2f}")
            st.metric("Purchases Made", num_transactions)
        
        st.write("---")
        st.write("**Account Settings:**")
        
        if st.button("🔄 Refresh Balance"):
            st.session_state.user_wallet = get_user_wallet(st.session_state.user_email)
            st.success("✅ Balance refreshed!")
            st.rerun()
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🆘 Contact Support"):
                st.info("📧 Email: support@halaldatasub.com\n\n📞 Phone: +234 XXX XXX XXXX")
        
        with col2:
            if st.button("📋 Terms & Conditions"):
                st.info("By using Halal Data Sub, you agree to our terms and conditions.")

# --- APP ROUTING ---
if __name__ == "__main__":
    if st.session_state.user_email:
        main_app()
    else:
        login()
