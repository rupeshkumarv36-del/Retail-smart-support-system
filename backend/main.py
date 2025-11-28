import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import Gemini SDK only if available
try:
    import google.generativeai as genai
except Exception:  # package not installed or import error
    genai = None

from backend.agents import ProductCatalogAgent, FAQAgent, SupportAgent

# ---------- Paths to JSON files ----------
BASE_DIR = Path(__file__).resolve().parent
PRODUCTS_DB_PATH = str(BASE_DIR / "products.json")
FAQ_DB_PATH = str(BASE_DIR / "faq.json")

# ---------- FastAPI app ----------
app = FastAPI(
    title="RetailSense Backend",
    description="Retail smart support system with multi-agent + Gemini LLM",
    version="1.0",
)

# CORS – allow all in dev (change before production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str

llm_model = None

if genai is not None:
    # Read API key from environment variables (recommended way)
    api_key = os.getenv("AIzaSyAZxTntJxR_dFieCV_db0zPp3Dwg_H8Wic") or os.getenv("AIzaSyAZxTntJxR_dFieCV_db0zPp3Dwg_H8Wic")

api_key = os.getenv("AIzaSyAZxTntJxR_dFieCV_db0zPp3Dwg_H8Wic")

if api_key:
    try:
        genai.configure(api_key=api_key)
        llm_model = genai.GenerativeModel("gemini-1.5-flash")
        print("[Gemini] Model initialized successfully.")
    except Exception as e:
        print(f"[Gemini] Failed to initialize model: {e}")
else:
    print("[Gemini] No API key found!")


def test_llm():
    if llm_model is None:
        return "LLM not initialized."

    response = llm_model.generate_content("Hello Gemini, are you ready?")
    return response.text

# ---------- Agents ----------
product_agent = ProductCatalogAgent(PRODUCTS_DB_PATH)
faq_agent = FAQAgent(FAQ_DB_PATH)
support_agent = SupportAgent(product_agent, faq_agent, llm_model)


@app.get("/")
def root():
    return {"message": "RetailSense backend is running"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    reply = support_agent.handle_query(req.message)
    return ChatResponse(reply=reply)
