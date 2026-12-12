import asyncio
import json
import re
from playwright.async_api import async_playwright

SEARCH_QUERIES = [
    "新竹市東區 咖啡廳", "新竹市北區 咖啡廳", "新竹市香山區 咖啡廳",
    "新竹縣竹北市 咖啡廳", "新竹縣竹東鎮 咖啡廳", "新竹縣新埔鎮 咖啡廳",
    "新竹縣關西鎮 咖啡廳", "新竹縣湖口鄉 咖啡廳", "新竹縣新豐鄉 咖啡廳",
    "新竹縣芎林鄉 咖啡廳", "新竹縣橫山鄉 咖啡廳", "新竹縣北埔鄉 咖啡廳",
    "新竹縣寶山鄉 咖啡廳"
]


def clean_text(text: str) -> str:
    if not text:
        return ""
    # 清除 Google Maps 圖示字元（如地址前的特殊符號）與多餘空白
    cleaned = re.sub(r"[\uE000-\uF8FF\u200B-\u200D\uFEFF]", "", str(text))
    return re.sub(r"\s+", " ", cleaned).strip()


def extract_coords_from_url(url: str):
    m = re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", url)
    if m:
        return float(m.group(1)), float(m.group(2))
    m2 = re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", url)
    if m2:
        return float(m2.group(1)), float(m2.group(2))
    return None, None


async def scrape_all_hsinchu_cafes():
    cafes_dict = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(locale="zh-TW")
        page = await context.new_page()

        for query in SEARCH_QUERIES:
            print(f"正在搜尋：{query}")
            await page.goto(
                f"https://www.google.com/maps/search/{query}",
                wait_until="domcontentloaded"
            )
            await page.wait_for_timeout(3000)

            feed = page.locator('div[role="feed"]')
            for _ in range(10):
                if await feed.count() > 0:
                    await feed.evaluate("(el) => el.scrollBy(0, 1500)")
                    await page.wait_for_timeout(1200)

            links = await page.locator('a[href*="/maps/place/"]').all()
            place_urls = []
            for link in links:
                href = await link.get_attribute("href")
                if href and href not in place_urls:
                    place_urls.append(href)

            for url in place_urls:
                try:
                    await page.goto(url, wait_until="domcontentloaded")
                    await page.wait_for_timeout(2000)

                    name = clean_text(await page.locator("h1").first.inner_text())
                    if not name or name in cafes_dict:
                        continue

                    lat, lng = extract_coords_from_url(page.url)
                    if not lat or not lng:
                        continue

                    addr_btn = page.locator('button[data-item-id="address"]')
                    area = clean_text(await addr_btn.inner_text()) if await addr_btn.count() > 0 else query.replace(" 咖啡廳", "")
                    if "新竹" not in area:
                        continue

                    reviews = []
                    review_els = await page.locator("span.wiI7pd").all()
                    for rv in review_els[:5]:
                        txt = clean_text(await rv.inner_text())
                        if txt:
                            reviews.append(txt)

                    if not reviews:
                        reviews = [f"位於{area}的咖啡廳"]

                    cafes_dict[name] = {
                        "name": name,
                        "area": area,
                        "lat": lat,
                        "lng": lng,
                        "reviews": reviews,
                        "googleMapUrl": page.url
                    }
                    print(f"已收錄：{name}")
                except Exception:
                    continue

        await browser.close()

    cafe_list = list(cafes_dict.values())
    output_obj = {
        "totalCount": len(cafe_list),
        "cafes": cafe_list
    }

    with open("cafes_data.js", "w", encoding="utf-8") as f:
        f.write("const HSINCHU_CAFES_DATA = " + json.dumps(output_obj, ensure_ascii=False, indent=2) + ";\n")

    print(f"完成！共收錄 {len(cafe_list)} 間咖啡廳，已輸出至 cafes_data.js")


if __name__ == "__main__":
    asyncio.run(scrape_all_hsinchu_cafes())