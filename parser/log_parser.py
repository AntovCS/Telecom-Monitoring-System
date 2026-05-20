import time
import requests
import os

TAG_MAP = {
    "<msrn-request>": "SRISM",
    "<sri-request>": "SRI",
    "<send-imsi-request>": "Send IMSI",
    "<psi-request>": "PSI",
    "<ati-request>": "ATI",
    "<ussn-request>": "USSN"
}

BACKEND_URL = "http://backend:8000/api/logs"
LOG_FILE = "/logs/telecom.log"

def follow(thefile):
    thefile.seek(0, os.SEEK_END)
    while True:
        line = thefile.readline()
        if not line:
            time.sleep(0.1)
            continue
        yield line

def process_line(line):
    parts = [p.strip() for p in line.split("|")]
    if len(parts) < 8: 
        return
    
    raw_tag = parts[3]
    request_type = TAG_MAP.get(raw_tag, "UNKNOWN")
    
    # Пакетиране на данните в JSON
    payload = {
        "ranid": parts[1],
        "hub_name": parts[2],
        "request_type": request_type,
        "status": parts[4],
        "error_message": parts[5] if parts[5] else None,
        "imsi": parts[6],
        "cell_id": parts[7]
    }
    
    try:
        requests.post(BACKEND_URL, json=payload)
        print(f"Successfully parsed and sent: {payload['ranid']} - {request_type}")
    except Exception as e:
        print(f"Error sending payload to backend: {e}")

if __name__ == "__main__":
    print("Parser is waiting for log file...")
    while not os.path.exists(LOG_FILE):
        time.sleep(1)
        
    with open(LOG_FILE, "r") as logfile:
        loglines = follow(logfile)
        for line in loglines:
            process_line(line)