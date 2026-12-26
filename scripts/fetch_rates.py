import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

RATES_FILE = Path("rates.json")
HKT = timezone(timedelta(hours=8))

# 防呆範圍：只接受 0.05% ~ 15% 之間的年利率，避免誤抓活動金額或年份
MIN_VALID_RATE = 0.0005
MAX_VALID_RATE = 0.15

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "zh-HK,zh;q=0.9,en;q=0.8",
}


def fetch_html(url: str, timeout: int = 15) -> str:
    req = Request(url, headers=HEADERS)
    with urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def is_valid_rate(rate: float) -> bool:
    return MIN_VALID_RATE <= rate <= MAX_VALID_RATE


def parse_welab_gosave(html: str) -> dict[str, float]:
    """
    嘗試從 WeLab Bank 公開定存頁面解析 3m / 6m / 12m 港元定存年利率。
    回傳例如 {"3m": 0.0315, "6m": 0.0325, "12m": 0.0347}
    """
    results: dict[str, float] = {}
    patterns = {
        "3m": r"3\s*個?月[^0-9%]{0,40}?(\d+(?:\.\d{1,2})?)\s*%",
        "6m": r"6\s*個?月[^0-9%]{0,40}?(\d+(?:\.\d{1,2})?)\s*%",
        "12m": r"12\s*個?月[^0-9%]{0,40}?(\d+(?:\.\d{1,2})?)\s*%",
    }
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)

    for term, pat in patterns.items():
        match = re.search(pat, text)
        if match:
            val = round(float(match.group(1)) / 100.0, 5)
            if is_valid_rate(val):
                results[term] = val
    return results


def update_bank_rates(data: dict, bank_id: str, new_rates: dict[str, float]) -> int:
    changed = 0
    for item in data.get("banks", []):
        if item.get("id") == bank_id and item.get("term") in new_rates:
            rate = new_rates[item["term"]]
            if item.get("promoRate") != rate or item.get("baseRate") != rate:
                item["baseRate"] = rate
                item["promoRate"] = rate
                changed += 1
    return changed


def main():
    if not RATES_FILE.exists():
        raise FileNotFoundError("找不到 rates.json")

    data = json.loads(RATES_FILE.read_text(encoding="utf-8"))
    if not isinstance(data.get("banks"), list) or not data["banks"]:
        raise ValueError("rates.json 缺少有效的 banks 陣列")

    total_changes = 0

    # 來源 1：WeLab Bank GoSave 2.0 公開頁
    try:
        welab_html = fetch_html("https://www.welab.bank/zh/feature/gosave2/")
        welab_rates = parse_welab_gosave(welab_html)
        if welab_rates:
            c = update_bank_rates(data, "welab", welab_rates)
            total_changes += c
            print(f"[WeLab] 解析成功: {welab_rates}，更新 {c} 筆")
        else:
            print("[WeLab] 未匹配到符合條件的利率，保留原值")
    except Exception as exc:
        print(f"[WeLab] 抓取略過（保留原值）: {exc}")

    # 若要擴充其他銀行，只需比照上方格式新增 fetch + parse 函式即可

    today_hkt = datetime.now(HKT).strftime("%Y-%m-%d")
    data["updatedAt"] = today_hkt

    RATES_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"完成：updatedAt={today_hkt}，共更新 {total_changes} 筆利率")


if __name__ == "__main__":
    main()
