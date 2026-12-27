import json, os
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import types

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

PROMPT = """
তুমি বাংলাদেশের সুপারমার্কেট প্রাইস কম্পেয়ারার 'দামতুলনা'।
ছবির পণ্যটি শনাক্ত করো এবং বাংলাদেশের প্রধান সুপারশপ (Shwapno, Agora, Meena Bazar, Unimart, Daily Shopping)
অনুযায়ী সম্ভাব্য/প্রাপ্ত বর্তমান দাম (BDT) বের করো।
শুধু valid JSON ফেরত দাও, অন্য কোনো লেখা নয়:
{
  "nameBn": "পণ্যের বাংলা নাম",
  "nameEn": "Product English name",
  "size": "সাইজ/ওজন",
  "emoji": "🧴",
  "barcode": "জানা থাকলে নাহলে N/A",
  "note": "অনুমানিক বা ওয়েব-ভিত্তিক দাম",
  "prices": [
    {"shop": "Shwapno", "price": 350, "oldPrice": 390, "offer": true}
  ]
}
"""

@app.get("/")
def health():
    return {"status": "ok", "service": "damtulna-api"}

@app.post("/api/identify-and-compare")
async def identify_and_compare(file: UploadFile = File(...)):
    image_bytes = await file.read()
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=file.content_type or "image/jpeg"),
            PROMPT,
        ],
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}],
            response_mime_type="application/json",
        ),
    )
    return json.loads(response.text)
