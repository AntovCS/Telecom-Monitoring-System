from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
from cryptography.fernet import Fernet
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
import time

app = FastAPI()

# 1. Security & Encryption
SECRET_KEY = b'8yW-_w8k1hM_5N37jR9s7X_hW9xR2-v0j9h9N1wX7wQ=' 
cipher_suite = Fernet(SECRET_KEY)

# 2. RDBMS Configuration (PostgreSQL)
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://telecom_user:telecom_pass@db:5432/telecom_db")

# Startup check
engine = None
for _ in range(10):
    try:
        engine = create_engine(DATABASE_URL)
        break
    except Exception:
        print("DB connection delayed, retrying in 2 seconds...")
        time.sleep(2)

Base = declarative_base()

# Declarative PostgreSQL Model
class TelecomLogDB(Base):
    __tablename__ = "telecom_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(Float, default=time.time)
    ranid = Column(String, index=True)
    msisdn = Column(String)
    request_type = Column(String)
    hub_name = Column(String)
    status = Column(String)
    error_message = Column(String, nullable=True)
    imsi = Column(String)       
    cell_id = Column(String)

if engine:
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
else:
    print("CRITICAL: Platform failed to connect to the PostgreSQL server.")

# Pydantic Schema
class TelecomSession(BaseModel):
    ranid: str
    msisdn: Optional[str] = None  # <--- ДОБАВЕНО ТУК
    request_type: str
    hub_name: str
    status: str
    imsi: Optional[str] = None
    cell_id: Optional[str] = None
    error_message: Optional[str] = None

@app.post("/api/logs")
async def receive_log(session: TelecomSession):
    # Step 1: Field-Level Encryption
    encrypted_imsi = None
    encrypted_cell = None
    
    if session.imsi:
        encrypted_imsi = cipher_suite.encrypt(session.imsi.encode()).decode()
    if session.cell_id:
        encrypted_cell = cipher_suite.encrypt(session.cell_id.encode()).decode()
        
    # Step 2: PostgreSQL Insertion
    db_status = "Successfully committed to PostgreSQL"
    try:
        db_session = SessionLocal()
        db_log = TelecomLogDB(
            timestamp=time.time(),
            ranid=session.ranid,
            msisdn=session.msisdn,
            request_type=session.request_type,
            hub_name=session.hub_name,
            status=session.status,
            error_message=session.error_message,
            imsi=encrypted_imsi,
            cell_id=encrypted_cell
        )
        db_session.add(db_log)
        db_session.commit()
        db_session.close()
    except Exception as e:
        db_status = f"DB Insert Failed: {e}"
        
    # Step 3: Console Log Output
    print("\n" + "="*45)
    print(f"💾 STREAM INTEGRATION: {session.ranid} -> {db_status}")
    print(f"MSISDN: {session.msisdn} | Event: {session.request_type} | Routing Hub: {session.hub_name}")
    print(f"Transaction Status: {session.status}")
    if session.error_message:
        print(f"Failure Details: {session.error_message}")
    if encrypted_imsi:
        print(f"🔒 Encrypted Payload (DB): {encrypted_imsi[:22]}...")
    print("="*45 + "\n")
    
    return {"message": "Processed", "ranid": session.ranid, "db_status": db_status}