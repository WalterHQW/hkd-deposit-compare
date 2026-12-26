import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

RATES_FILE = Path("rates.json")
HKT = timezone(timedelta(hours=8))

def main():
    if not RATES_FILE.exists():
        raise FileNotFoundError("找不到 rates.json")

    data = json.loads(RATES_FILE.read_text(encoding="utf-8"))
    if not isinstance(data.get("banks"), list) or not data["banks"]:
        raise ValueError("rates.json 缺少有效的 banks 陣列")

    # 預留位置：日後可在此接入公開費率解析，僅在數值合法時覆寫
    today_hkt = datetime.now(HKT).strftime("%Y-%m-%d")
    data["updatedAt"] = today_hkt

    RATES_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )
    print(f"Updated rates.json timestamp to {today_hkt}")

if __name__ == "__main__":
    main()
