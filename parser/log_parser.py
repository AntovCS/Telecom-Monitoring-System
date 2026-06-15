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
    if len(parts) < 9: 
        return
    
    # 0: timestamp, 1: ranid, 2: msisdn, 3: hub, 4: tag, 5: status, 6: error, 7: imsi, 8: cell_id
    raw_tag = parts[4]
    request_type = TAG_MAP.get(raw_tag, "UNKNOWN")
    
    payload = {
        "ranid": parts[1],
        "msisdn": parts[2],
        "hub_name": parts[3],
        "request_type": request_type,
        "status": parts[5],
        "error_message": parts[6] if parts[6] else None,
        "imsi": parts[7],
        "cell_id": parts[8]
    }
    
    try:
        requests.post(BACKEND_URL, json=payload)
        print(f"Successfully parsed and sent: {payload['ranid']} - {payload['msisdn']} - {request_type}")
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