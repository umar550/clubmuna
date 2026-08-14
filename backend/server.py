from fastapi import FastAPI, APIRouter
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")  # Ignore MongoDB's _id field
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

class NewsletterSignup(BaseModel):
    email: EmailStr

class OrderCreate(BaseModel):
    items: list
    email: EmailStr
    total: float

# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "MUNA CLUB API"}

@api_router.get("/products")
async def get_products(category: Optional[str] = None):
    products = [
        {"id":"p1","name":"The Muna Oversized Tee","price":68,"category":"Streetwear","color":"Washed Black","sizes":["XS","S","M","L","XL"],"rating":4.9,"reviews":42,"stock":"In stock","image":"https://images.unsplash.com/photo-1601063476271-a159c71ab0b3?auto=format&fit=crop&w=900&q=85","description":"A heavyweight cotton tee with a relaxed, dropped-shoulder fit and signature MUNA CLUB mark."},
        {"id":"p2","name":"Raw Edge Cargo","price":128,"category":"Women","color":"Concrete","sizes":["26","28","30","32"],"rating":4.8,"reviews":28,"stock":"Low stock","image":"https://images.unsplash.com/photo-1689044611227-3267fabaf76a?auto=format&fit=crop&w=900&q=85","description":"Utility cargo pants cut in a structured cotton twill with an adjustable waist."},
        {"id":"p3","name":"Club Varsity Hoodie","price":110,"category":"Men","color":"Heather Grey","sizes":["S","M","L","XL"],"rating":4.9,"reviews":61,"stock":"In stock","image":"https://images.unsplash.com/photo-1556821840-3a63f95609a7?auto=format&fit=crop&w=900&q=85","description":"Heavyweight fleece, brushed inside. Built for late nights and early starts."},
        {"id":"p4","name":"Panel Denim Jacket","price":168,"category":"New Arrivals","color":"Indigo Wash","sizes":["S","M","L"],"rating":4.7,"reviews":19,"stock":"In stock","image":"https://images.unsplash.com/photo-1551537482-f2075a1d41f2?auto=format&fit=crop&w=900&q=85","description":"A cropped denim layer with contrast paneling and a sharp western shoulder."},
        {"id":"p5","name":"Wide Leg 93","price":118,"category":"Women","color":"Stone","sizes":["26","28","30","32"],"rating":4.8,"reviews":36,"stock":"In stock","image":"https://images.unsplash.com/photo-1541099649105-f69ad21f3246?auto=format&fit=crop&w=900&q=85","description":"A full-length wide-leg jean with a clean, architectural silhouette."},
        {"id":"p6","name":"Utility Overshirt","price":142,"category":"Men","color":"Olive","sizes":["S","M","L","XL"],"rating":4.6,"reviews":17,"stock":"Low stock","image":"https://images.unsplash.com/photo-1551488831-00ddcb6c6bd3?auto=format&fit=crop&w=900&q=85","description":"A versatile overshirt in garment-dyed canvas with oversized utility pockets."}
    ]
    return [p for p in products if not category or category.lower() in p["category"].lower() or category == "All"]

@api_router.post("/newsletter")
async def newsletter_signup(input: NewsletterSignup):
    return {"success": True, "message": "Welcome to the club."}

@api_router.post("/orders")
async def create_order(input: OrderCreate):
    order = {"id": f"MC-{uuid.uuid4().hex[:8].upper()}", "email": input.email, "items": input.items, "total": input.total, "created_at": datetime.now(timezone.utc).isoformat()}
    await db.orders.insert_one({**order})
    return order

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    
    # Convert to dict and serialize datetime to ISO string for MongoDB
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    _ = await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    # Exclude MongoDB's _id field from the query results
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    
    # Convert ISO string timestamps back to datetime objects
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    
    return status_checks

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()