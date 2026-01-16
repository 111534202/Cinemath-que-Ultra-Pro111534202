import json, csv

DB_FILE = "movies_db.json"

def load_data():
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # 自動修復舊資料中可能缺失的欄位
            for m in data:
                m.setdefault('genre', '其他')
                m.setdefault('user_rating', 0.0)
                m.setdefault('favorite', False)
            return data
    except: return []

def save_data(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def export_csv(data):
    if not data: return False
    try:
        with open("影視百科匯出.csv", "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        return True
    except: return False