import json
import re

# 1. 讀取原本的 cafes_data.js
with open("cafes_data.js", "r", encoding="utf-8") as f:
    raw_text = f.read()

# 取出 JSON 內容
json_str = re.sub(r"^.*?=\s*", "", raw_text, count=1).rstrip(";\n ")
data = json.loads(json_str)

# 2. 設定保留與排除規則
# 店名只要包含這些字，一定保留
keep_keywords = ["咖啡", "cafe", "café", "coffee", "roast", "烘豆", "手沖", "喫茶", "espresso", "latte"]

# 店名包含這些字，且不含上面的咖啡關鍵字時，直接排除
exclude_keywords = [
    "公司", "企業", "有限", "工業", "科技", "商行", "事務所", "診所", "醫院", "藥局",
    "水餃", "牛肉麵", "小吃", "熱炒", "火鍋", "燒肉", "居酒屋", "餐酒館", "便當", "自助餐",
    "蟲蟲餐廳", "海產", "麵食", "早餐店", "美髮", "美容", "美甲", "汽車", "機車", "民宿", "飯店"
]

cleaned_cafes = []
removed_cafes = []

for cafe in data["cafes"]:
    name_lower = cafe.get("name", "").lower()
    
    has_coffee_word = any(k in name_lower for k in keep_keywords)
    has_bad_word = any(k in name_lower for k in exclude_keywords)
    
    # 條件：店名有咖啡相關字眼，或是（沒有踩到排除黑名單，且評論裡多次提到咖啡）
    reviews_text = " ".join(cafe.get("reviews", [])).lower()
    coffee_mentions = reviews_text.count("咖啡") + reviews_text.count("手沖") + reviews_text.count("拿鐵")
    
    if has_coffee_word or (not has_bad_word and coffee_mentions >= 1):
        cleaned_cafes.append(cafe)
    else:
        removed_cafes.append(cafe.get("name", ""))

# 3. 寫回新的 cafes_data.js
data["cafes"] = cleaned_cafes
with open("cafes_data.js", "w", encoding="utf-8") as f:
    f.write("const HSINCHU_CAFES_DATA = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n")

print(f"原本共 {len(data['cafes']) + len(removed_cafes)} 間，過濾後剩下 {len(cleaned_cafes)} 間！")
print("被排除的店家範例：", removed_cafes[:20])