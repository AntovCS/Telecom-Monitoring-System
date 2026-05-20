import time
import uuid
import random
import os

HUBS = ["BICS", "Syniverse", "Ibasis", "Tele2"]
LOG_FILE = "/logs/telecom.log"
MODE_FILE = "/logs/power_mode.txt"

def get_power_mode():
    if os.path.exists(MODE_FILE):
        with open(MODE_FILE, "r") as f:
            return f.read().strip() == "ON"
    return False

def generate_session_flow(file_handle, is_power_mode):
    ranid = f"RAN-{uuid.uuid4().hex[:8].upper()}"
    hub = random.choice(HUBS)
    imsi = f"28401{random.randint(1000000000, 9999999999)}"
    cell_id = f"CELL-{random.randint(1000, 9999)}"
    
    flow_sequence = []
    
    # Офанзивни вектори (Активират се по-често в Power Mode)
    if is_power_mode and random.random() > 0.4:
        attack_type = random.choice(["location_tracking", "sms_intercept"])
        if attack_type == "location_tracking":
            # Брутална лавина от заявки към едно IMSI
            flow_sequence = ["<sri-request>", "<ati-request>", "<ati-request>", "<ati-request>", "<ati-request>", "<ati-request>", "<ati-request>"]
        else:
            flow_sequence = ["<msrn-request>", "<ussn-request>"]
    else:
        # Легитимен трафик
        flow_sequence.append(random.choice(["<msrn-request>", "<sri-request>", "<send-imsi-request>"]))
        if random.random() > 0.3:
            flow_sequence.append(random.choice(["<psi-request>", "<ati-request>"]))

    for tag in flow_sequence:
        success_rate = 0.6 if (is_power_mode and len(flow_sequence) > 2) else 0.95
        is_success = random.random() < success_rate
        status = "success" if is_success else "failed"
        error = "" if is_success else random.choice(["Routing Error", "Unknown Subscriber", "System Failure"])
        
        log_line = f"{time.time()}|{ranid}|{hub}|{tag}|{status}|{error}|{imsi}|{cell_id}\n"
        
        # Пишем директно в отворения буфер
        file_handle.write(log_line)
        
        # За да не забива терминала, в Power Mode принтираме само 5% от логовете
        if not is_power_mode or random.random() < 0.05:
            print(f"[{'POWER' if is_power_mode else 'NORMAL'}] {ranid} via {hub} -> {tag}")
        
        if not is_success:
            break
            
        if not is_power_mode:
            time.sleep(0.5) # Пауза между стъпките САМО в нормален режим

if __name__ == "__main__":
    os.makedirs("/logs", exist_ok=True)
    print("Starting CALIBRATED NITRO Stateful Telecom Generator...")
    
    last_check_time = 0
    is_power_mode = False
    loop_counter = 0
    
    with open(LOG_FILE, "a") as file_handle:
        while True:
            current_time = time.time()
            # Проверяваме бутона по-често (на всеки 0.5 секунди) за мигновена реакция
            if current_time - last_check_time > 0.5:
                is_power_mode = get_power_mode()
                last_check_time = current_time
                
            generate_session_flow(file_handle, is_power_mode)
            
            loop_counter += 1
            # Намаляваме буфера на 10, за да виждаме данните по-често в реално време
            if not is_power_mode or loop_counter % 10 == 0:
                file_handle.flush()
            
            if not is_power_mode:
                time.sleep(3.0)
            else:
                # Калибриран режим: ~10 сесии в секунда. 
                # Създава натоварване, но позволява на Парсъра да диша и на Дашборда да реагира!
                time.sleep(0.1)