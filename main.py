import os
import json
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import types

app = FastAPI(title="DamTulna AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def rank_prices(prices: list[dict]) -> dict:
    valid = [p for p in prices if isinstance(p.get("price"), (int, float))]
    ranked = sorted(valid, key=lambda x: x["price"])
    best = ranked[0] if ranked else None
    savings = 0
    discount_pct = 0
    if best and best.get("old_price") and best["old_price"] > best["price"]:
        savings = round(best["old_price"] - best["price"], 2)
        discount_pct = round(((best["old_price"] - best["price"]) / best["old_price"]) * 100)
    return {
        "ranked_prices": ranked,
        "cheapest_shop": best["shop"] if best else None,
        "best_price": best["price"] if best else None,
        "savings": savings,
        "discount_pct": discount_pct,
    }

@app.post("/api/lookup")
async def lookup_product(
    barcode: str = Form(default=""),
    image: UploadFile | None = File(default=None),
):
    contents = []
    prompt = (
        "Identify this Bangladeshi retail product from the barcode/image. "
        "Return ONLY valid JSON with keys: name_en, name_bn, brand, size, barcode, category. "
        "Do not invent prices."
    )
    if barcode:
        prompt += f"\nBarcode: {barcode}"
    contents.append(prompt)

    if image:
        img_bytes = await image.read()
        contents.append(
            types.Part.from_bytes(data=img_bytes, mime_type=image.content_type or "image/jpeg")
        )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=contents,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    product_info = json.loads(response.text)

    live_prices: list[dict] = []
    summary = rank_prices(live_prices)
    return {
        "product": product_info,
        "live_prices_found": len(live_prices) > 0,
        **summary,
    }
