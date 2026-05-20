import streamlit as st
from sqlalchemy import create_engine
import pandas as pd
from cryptography.fernet import Fernet
import os
import datetime

st.set_page_config(page_title="Telecom SRE Dashboard", page_icon="📡", layout="wide")

SECRET_KEY = b'8yW-_w8k1hM_5N37jR9s7X_hW9xR2-v0j9h9N1wX7wQ=' 
cipher_suite = Fernet(SECRET_KEY)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://telecom_user:telecom_pass@db:5432/telecom_db")
engine = create_engine(DATABASE_URL)

def decrypt_data(encrypted_text):
    if not encrypted_text:
        return "N/A"
    try:
        return cipher_suite.decrypt(encrypted_text.encode()).decode()
    except:
        return "Decryption failed"

# --- SIDEBAR CONTROLS ---
st.sidebar.header("⚙️ System Controls")
mode_file = "/logs/power_mode.txt"

current_mode = "OFF"
if os.path.exists(mode_file):
    with open(mode_file, "r") as f:
        current_mode = f.read().strip()

power_mode = st.sidebar.toggle("🚀 Power Mode (Stress Test)", value=(current_mode == "ON"))
new_mode = "ON" if power_mode else "OFF"

if new_mode != current_mode:
    with open(mode_file, "w") as f:
        f.write(new_mode)
    st.sidebar.success(f"Power Mode is now {new_mode}")
    st.rerun()

# --- MAIN UI ---
st.title("📡 Telecommunication SRE Dashboard")
st.markdown("Monitoring SS7/Diameter signaling with real-time Field-Level Encryption.")
if new_mode == "ON":
    st.error("⚠️ WARNING: Power Mode is ACTIVE. High signaling volume and anomaly injection in progress.")

st.divider()

search_ranid = st.text_input("🔍 Enter Correlation ID (RANID) to trace session flow:", placeholder="e.g., RAN-DB8A2892")

if search_ranid:
    search_ranid = search_ranid.strip().upper()
    query = f"SELECT * FROM telecom_logs WHERE ranid = '{search_ranid}' ORDER BY timestamp ASC"
    
    try:
        df = pd.read_sql(query, engine)
        if df.empty:
            st.warning(f"No records found for identifier {search_ranid}.")
        else:
            st.success(f"Found {len(df)} steps for session {search_ranid}.")
            for index, row in df.iterrows():
                real_imsi = decrypt_data(row['imsi'])
                real_cell = decrypt_data(row['cell_id'])
                time_str = datetime.datetime.fromtimestamp(row['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
                
                if row['status'] == 'success':
                    with st.expander(f"🟢 STEP {index + 1}: {row['request_type']} (Success) - {time_str}"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Hub:** {row['hub_name']}")
                            st.write(f"**Status:** ✅ Success")
                        with col2:
                            st.write(f"**🔒 Decrypted IMSI:** `{real_imsi}`")
                            st.write(f"**📍 Decrypted Cell:** `{real_cell}`")
                else:
                    with st.expander(f"🔴 STEP {index + 1}: {row['request_type']} (Failed) - {time_str}"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Hub:** {row['hub_name']}")
                            st.write(f"**Status:** ❌ Failed")
                            st.error(f"**Reason:** {row['error_message']}")
                        with col2:
                            st.write(f"**🔒 Decrypted IMSI:** `{real_imsi}`")
                            st.write(f"**📍 Decrypted Cell:** `{real_cell}`")
                            
    except Exception as e:
        st.error(f"Database connection error: {e}")