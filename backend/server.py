from fastapi import FastAPI, APIRouter, HTTPException, File, UploadFile, Header, Depends
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import aiofiles
from pathlib import Path
from pydantic import BaseModel
from typing import List, Optional
import uuid
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

UPLOAD_DIR = ROOT_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

SECRET_KEY = os.environ.get('SECRET_KEY', 'az-distribution-jwt-secret-2026')
ALGORITHM = "HS256"

app = FastAPI(title="AZ Distribution API")
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ── Models ───────────────────────────────────────────────────────────────────

class AdminLoginData(BaseModel):
    password: str

class ContactInquiry(BaseModel):
    full_name: str
    business_name: str
    phone: str
    email: Optional[str] = None
    message: Optional[str] = None

class ContactResponse(BaseModel):
    id: str
    full_name: str
    business_name: str
    phone: str
    email: Optional[str] = None
    message: Optional[str] = None
    timestamp: str

class Product(BaseModel):
    id: int
    product_name: str
    category: str
    price: Optional[str] = "Contact for pricing"
    image_url: str
    description: str
    stock_status: str = "Available"

class ProductCreate(BaseModel):
    product_name: str
    category: str
    description: str
    price: Optional[str] = "Contact for pricing"
    image_url: str
    stock_status: str = "Available"


# ── Seed Data ─────────────────────────────────────────────────────────────────

SEED_PRODUCTS = [
    {"id": 1, "product_name": "Shirin Asal Premium Chocolate Box", "category": "chocolates", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/3735642/pexels-photo-3735642.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Authentic Iranian chocolate assortment gift box — 24 pieces of milk & dark chocolates, imported directly from Iran", "stock_status": "Available"},
    {"id": 2, "product_name": "Golden Milk Chocolate Bars", "category": "chocolates", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/918327/pexels-photo-918327.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Creamy Iranian milk chocolate bars — bulk pack of 24 units, 80g each, wholesale pricing available", "stock_status": "Available"},
    {"id": 3, "product_name": "Patchi Dark Chocolate Collection", "category": "chocolates", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/3026808/pexels-photo-3026808.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Premium 70% dark chocolate collection directly imported from Iran — gift-ready luxury packaging", "stock_status": "Available"},
    {"id": 4, "product_name": "Persian Truffle Delight", "category": "chocolates", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/4686960/pexels-photo-4686960.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Authentic Iranian truffle chocolates with nut filling — 500g wholesale bulk packs", "stock_status": "Available"},
    {"id": 5, "product_name": "Hamid Wafer Chocolate Rolls", "category": "chocolates", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/1055272/pexels-photo-1055272.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Crispy wafer rolls coated in rich Iranian chocolate — 300g per box, popular retail item", "stock_status": "Available"},
    {"id": 6, "product_name": "Rose Cream Chocolate Assortment", "category": "chocolates", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/5061001/pexels-photo-5061001.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Elegant rose water-infused cream chocolates — distinctly Iranian flavor, premium retail packaging", "stock_status": "Available"},
    {"id": 7, "product_name": "Persian Nougat (Gaz-e-Isfahan)", "category": "confectionery", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/1126359/pexels-photo-1126359.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Authentic Isfahan Gaz — pistachio & almond nougat, 500g premium packaging, a classic Iranian delicacy", "stock_status": "Available"},
    {"id": 8, "product_name": "Saffron Rock Candy (Nabat)", "category": "confectionery", "price": "Contact for pricing", "image_url": "https://images.unsplash.com/photo-1630381681941-1ed9a4091845?crop=entropy&cs=srgb&fm=jpg&w=400", "description": "Pure Iranian saffron rock candy on sticks — authentic flavor, 300g packs, perfect for tea", "stock_status": "Available"},
    {"id": 9, "product_name": "Rose Water Turkish Delight", "category": "confectionery", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/4046654/pexels-photo-4046654.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Traditional rose water delight with pistachio center — 400g wholesale boxes, high customer demand", "stock_status": "Available"},
    {"id": 10, "product_name": "Iranian Halva Premium Tins", "category": "confectionery", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/5638263/pexels-photo-5638263.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Authentic sesame-based halva with pistachio — 500g premium tins, an Iranian heritage product", "stock_status": "Available"},
    {"id": 11, "product_name": "Badam Pistachio Mix", "category": "confectionery", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/2373520/pexels-photo-2373520.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Premium Iranian almonds and pistachios — lightly salted, 500g resealable bags for retail", "stock_status": "Available"},
    {"id": 12, "product_name": "Mango Lava Shak Sheet", "category": "lava-shak", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/4110251/pexels-photo-4110251.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Authentic Iranian dried mango fruit leather sheets — tangy & sweet, 200g, a bestselling snack", "stock_status": "Available"},
    {"id": 13, "product_name": "Sour Plum Lava Sheet", "category": "lava-shak", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/2872755/pexels-photo-2872755.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Traditional Persian sour plum lava sheets — bold tangy flavor, 200g packs, high reorder demand", "stock_status": "Available"},
    {"id": 14, "product_name": "Tamarind Spice Lava Sheet", "category": "lava-shak", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/1028714/pexels-photo-1028714.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Spicy tamarind fruit leather with salt and spice — authentic Iranian street snack, 150g packs", "stock_status": "Available"},
    {"id": 15, "product_name": "Mixed Berry Lava Sheet", "category": "lava-shak", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/1132047/pexels-photo-1132047.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Mixed Iranian berries fruit leather — naturally sweet and tangy, 200g, popular with all age groups", "stock_status": "Available"},
    {"id": 16, "product_name": "Watermelon Lava Sheet", "category": "lava-shak", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/1313267/pexels-photo-1313267.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Summer watermelon lava sheets — refreshing Iranian snack, 150g packs, seasonal bestseller", "stock_status": "Available"},
    {"id": 17, "product_name": "Persian Pomegranate Juice", "category": "juices", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/1337825/pexels-photo-1337825.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "100% pure Iranian pomegranate juice — 1L bottles, rich in antioxidants, premium retail product", "stock_status": "Available"},
    {"id": 18, "product_name": "Saffron Rose Water Drink", "category": "juices", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/2109099/pexels-photo-2109099.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Traditional Iranian saffron-infused beverage — 330ml cans, bulk packs of 6 or 24 units", "stock_status": "Available"},
    {"id": 19, "product_name": "Cherry Sour Beverage", "category": "juices", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/1269043/pexels-photo-1269043.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Authentic Iranian sour cherry drink — 330ml, available in packs of 6 or 24 cans wholesale", "stock_status": "Available"},
    {"id": 20, "product_name": "Mint Lime Sharbat Syrup", "category": "juices", "price": "Contact for pricing", "image_url": "https://images.pexels.com/photos/3786157/pexels-photo-3786157.jpeg?auto=compress&cs=tinysrgb&w=400", "description": "Traditional Persian sharbat syrup — makes 30 servings per bottle, 750ml, highly popular in summer", "stock_status": "Available"},
]


# ── Auth Helpers ──────────────────────────────────────────────────────────────

def create_admin_token() -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=24)
    return jwt.encode({"admin": True, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)

async def get_admin_user(authorization: Optional[str] = Header(None)) -> bool:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if not payload.get("admin"):
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return True


# ── Startup Seed ───────────────────────────────────────────────────────────────

@app.on_event("startup")
async def seed_products():
    count = await db.products.count_documents({})
    if count == 0:
        await db.products.insert_many(SEED_PRODUCTS)
        logger.info(f"Seeded {len(SEED_PRODUCTS)} products to MongoDB")
    else:
        logger.info(f"Products already seeded ({count} found)")


# ── Public Routes ─────────────────────────────────────────────────────────────

@api_router.get("/health")
async def health():
    return {"status": "ok", "service": "AZ Distribution API"}


@api_router.get("/products", response_model=List[Product])
async def get_products(category: Optional[str] = None):
    query = {}
    if category and category != "all":
        query["category"] = category
    products = await db.products.find(query, {"_id": 0}).sort("id", 1).to_list(1000)
    return products


@api_router.post("/contact", response_model=ContactResponse)
async def submit_contact(inquiry: ContactInquiry):
    doc = {
        "id": str(uuid.uuid4()),
        "full_name": inquiry.full_name,
        "business_name": inquiry.business_name,
        "phone": inquiry.phone,
        "email": inquiry.email,
        "message": inquiry.message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    await db.contact_inquiries.insert_one(doc)
    doc.pop("_id", None)
    return ContactResponse(**doc)


# ── Admin Routes ──────────────────────────────────────────────────────────────

@api_router.post("/admin/login")
async def admin_login(data: AdminLoginData):
    if data.password == os.environ.get('ADMIN_PASSWORD', 'azdist2026'):
        token = create_admin_token()
        return {"token": token, "message": "Login successful"}
    raise HTTPException(status_code=401, detail="Invalid password")


@api_router.get("/admin/stats")
async def admin_stats(_: bool = Depends(get_admin_user)):
    products_count = await db.products.count_documents({})
    inquiries_count = await db.contact_inquiries.count_documents({})
    recent = await db.contact_inquiries.find({}, {"_id": 0}).sort("timestamp", -1).limit(5).to_list(5)
    return {
        "products_count": products_count,
        "inquiries_count": inquiries_count,
        "recent_inquiries": recent,
    }


@api_router.get("/admin/products")
async def admin_get_products(_: bool = Depends(get_admin_user)):
    products = await db.products.find({}, {"_id": 0}).sort("id", 1).to_list(1000)
    return products


@api_router.post("/admin/products")
async def admin_create_product(product: ProductCreate, _: bool = Depends(get_admin_user)):
    all_ids = await db.products.distinct("id")
    new_id = max(all_ids, default=0) + 1
    doc = product.model_dump()
    doc["id"] = new_id
    await db.products.insert_one(doc)
    doc.pop("_id", None)
    return doc


@api_router.put("/admin/products/{product_id}")
async def admin_update_product(product_id: int, product: ProductCreate, _: bool = Depends(get_admin_user)):
    doc = product.model_dump()
    result = await db.products.update_one({"id": product_id}, {"$set": doc})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    doc["id"] = product_id
    return doc


@api_router.delete("/admin/products/{product_id}")
async def admin_delete_product(product_id: int, _: bool = Depends(get_admin_user)):
    result = await db.products.delete_one({"id": product_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted successfully"}


@api_router.post("/admin/upload")
async def upload_image(file: UploadFile = File(...), _: bool = Depends(get_admin_user)):
    ext = Path(file.filename).suffix.lower() if file.filename else ".jpg"
    if ext not in [".jpg", ".jpeg", ".png", ".webp", ".gif"]:
        raise HTTPException(400, "Invalid file type. Allowed: jpg, jpeg, png, webp, gif")
    filename = f"{uuid.uuid4()}{ext}"
    file_path = UPLOAD_DIR / filename
    async with aiofiles.open(str(file_path), "wb") as f:
        content = await file.read()
        await f.write(content)
    return {"url": f"/api/static/uploads/{filename}"}


# ── App Setup ─────────────────────────────────────────────────────────────────

app.include_router(api_router)

# Serve uploaded images
app.mount("/api/static", StaticFiles(directory=str(ROOT_DIR / "static")), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
