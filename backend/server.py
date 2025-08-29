from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
from enum import Enum
import bcrypt
import jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="ICD201 Course Management System")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-here')

# Enums
class UserRole(str, Enum):
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"

class ResourceType(str, Enum):
    COMPUTER = "computer"
    IPAD = "ipad"
    PRINTER_3D = "printer_3d"
    AUDIO_USB = "audio_usb"
    SOFTWARE = "software"
    DOCUMENT = "document"

class ActivityType(str, Enum):
    LECTURE = "lecture"
    PRACTICAL = "practical"
    PROJECT = "project"
    ASSESSMENT = "assessment"
    DISCUSSION = "discussion"

# Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    email: str
    full_name: str
    role: UserRole
    password_hash: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True

class UserCreate(BaseModel):
    username: str
    email: str
    full_name: str
    role: UserRole
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class Resource(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    type: ResourceType
    description: str
    available_quantity: int
    total_quantity: int
    specifications: Optional[str] = None

class Activity(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    type: ActivityType
    duration_hours: float
    learning_objectives: List[str]
    resources_needed: List[str]  # Resource IDs
    instructions: str
    assessment_criteria: Optional[str] = None

class Lesson(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    duration_hours: float
    learning_objectives: List[str]
    activities: List[Activity]
    homework: Optional[str] = None

class Unit(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    unit_number: int
    title: str
    description: str
    duration_hours: float
    learning_expectations: List[str]
    overall_objectives: List[str]
    lessons: List[Lesson]

class Course(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    code: str = "ICD201"
    title: str = "Technologies numériques et innovations dans un monde en évolution"
    description: str
    total_hours: int = 110
    duration_months: float = 4.5
    curriculum_year: str
    units: List[Unit]
    created_by: str  # User ID
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class StudentProgress(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    student_id: str
    course_id: str
    unit_id: str
    lesson_id: str
    activity_id: Optional[str] = None
    completed: bool = False
    completion_date: Optional[datetime] = None
    grade: Optional[float] = None
    notes: Optional[str] = None

# Authentication helpers
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_jwt_token(user_id: str, username: str, role: str):
    payload = {
        'user_id': user_id,
        'username': username,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        user_id = payload.get('user_id')
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user = await db.users.find_one({"id": user_id})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        return User(**user)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Authentication routes
@api_router.post("/auth/register")
async def register_user(user_data: UserCreate):
    # Check if user exists
    existing = await db.users.find_one({"$or": [{"username": user_data.username}, {"email": user_data.email}]})
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already exists")
    
    # Create user
    user = User(
        username=user_data.username,
        email=user_data.email,
        full_name=user_data.full_name,
        role=user_data.role,
        password_hash=hash_password(user_data.password)
    )
    
    await db.users.insert_one(user.dict())
    return {"message": "User created successfully", "user_id": user.id}

@api_router.post("/auth/login")
async def login_user(credentials: UserLogin):
    user = await db.users.find_one({"username": credentials.username})
    if not user or not verify_password(credentials.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_jwt_token(user['id'], user['username'], user['role'])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user['id'],
            "username": user['username'],
            "role": user['role'],
            "full_name": user['full_name']
        }
    }

@api_router.get("/auth/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return current_user

# Course routes
@api_router.get("/courses", response_model=List[Course])
async def get_courses(current_user: User = Depends(get_current_user)):
    courses = await db.courses.find().to_list(1000)
    return [Course(**course) for course in courses]

@api_router.get("/courses/{course_id}", response_model=Course)
async def get_course(course_id: str, current_user: User = Depends(get_current_user)):
    course = await db.courses.find_one({"id": course_id})
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return Course(**course)

@api_router.post("/courses", response_model=Course)
async def create_course(course: Course, current_user: User = Depends(get_current_user)):
    if current_user.role not in [UserRole.ADMIN, UserRole.TEACHER]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    course.created_by = current_user.id
    await db.courses.insert_one(course.dict())
    return course

@api_router.put("/courses/{course_id}", response_model=Course)
async def update_course(course_id: str, course_data: Course, current_user: User = Depends(get_current_user)):
    if current_user.role not in [UserRole.ADMIN, UserRole.TEACHER]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    course_data.updated_at = datetime.utcnow()
    result = await db.courses.replace_one({"id": course_id}, course_data.dict())
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Course not found")
    return course_data

# Resources routes
@api_router.get("/resources", response_model=List[Resource])
async def get_resources(current_user: User = Depends(get_current_user)):
    resources = await db.resources.find().to_list(1000)
    return [Resource(**resource) for resource in resources]

@api_router.post("/resources", response_model=Resource)
async def create_resource(resource: Resource, current_user: User = Depends(get_current_user)):
    if current_user.role not in [UserRole.ADMIN, UserRole.TEACHER]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    await db.resources.insert_one(resource.dict())
    return resource

# Progress routes
@api_router.get("/progress/student/{student_id}")
async def get_student_progress(student_id: str, current_user: User = Depends(get_current_user)):
    if current_user.role == UserRole.STUDENT and current_user.id != student_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    progress = await db.progress.find({"student_id": student_id}).to_list(1000)
    return [StudentProgress(**p) for p in progress]

@api_router.post("/progress", response_model=StudentProgress)
async def update_progress(progress: StudentProgress, current_user: User = Depends(get_current_user)):
    await db.progress.insert_one(progress.dict())
    return progress

# Initialize default curriculum
@api_router.post("/initialize-icd201")
async def initialize_icd201_curriculum(current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Check if ICD201 already exists
    existing = await db.courses.find_one({"code": "ICD201"})
    if existing:
        return {"message": "ICD201 curriculum already exists"}
    
    # Create ICD201 curriculum according to Ontario standards
    icd201_course = Course(
        code="ICD201",
        title="Technologies numériques et innovations dans un monde en évolution",
        description="Ce cours explore les technologies numériques émergentes et leur impact sur la société, l'économie et l'innovation. Les étudiants développent des compétences en pensée critique, résolution de problèmes et création numérique.",
        curriculum_year="2024-2025",
        created_by=current_user.id,
        units=[
            Unit(
                unit_number=1,
                title="Fondements des technologies numériques",
                description="Introduction aux concepts fondamentaux des technologies numériques et à leur évolution historique.",
                duration_hours=25,
                learning_expectations=[
                    "Comprendre l'évolution des technologies numériques",
                    "Analyser l'impact des innovations technologiques",
                    "Identifier les composants essentiels des systèmes numériques"
                ],
                overall_objectives=[
                    "Développer une compréhension des principes de base des technologies numériques",
                    "Établir des connexions entre l'innovation technologique et les besoins sociétaux"
                ],
                lessons=[
                    Lesson(
                        title="Histoire et évolution des technologies numériques",
                        description="Exploration chronologique des innovations technologiques majeures",
                        duration_hours=3,
                        learning_objectives=[
                            "Identifier les étapes clés de l'évolution technologique",
                            "Comprendre les facteurs qui influencent l'innovation"
                        ],
                        activities=[
                            Activity(
                                title="Ligne du temps interactive",
                                description="Création d'une ligne du temps des innovations technologiques",
                                type=ActivityType.PROJECT,
                                duration_hours=2,
                                learning_objectives=["Rechercher et organiser l'information historique"],
                                resources_needed=["computer", "ipad"],
                                instructions="Utiliser les ordinateurs pour rechercher et créer une présentation interactive sur l'évolution des technologies numériques de 1950 à aujourd'hui."
                            )
                        ]
                    )
                ]
            ),
            Unit(
                unit_number=2,
                title="Innovation et création numérique",
                description="Développement de compétences en création numérique et compréhension des processus d'innovation.",
                duration_hours=30,
                learning_expectations=[
                    "Maîtriser les outils de création numérique",
                    "Comprendre le processus d'innovation",
                    "Développer des solutions créatives aux défis contemporains"
                ],
                overall_objectives=[
                    "Utiliser efficacement les technologies de création numérique",
                    "Appliquer les principes de design thinking"
                ],
                lessons=[
                    Lesson(
                        title="Impression 3D et prototypage",
                        description="Apprentissage des principes de l'impression 3D et création de prototypes",
                        duration_hours=5,
                        learning_objectives=[
                            "Comprendre les principes de l'impression 3D",
                            "Créer et imprimer un prototype simple"
                        ],
                        activities=[
                            Activity(
                                title="Conception et impression d'un objet utile",
                                description="Concevoir et imprimer un objet résolvant un problème quotidien",
                                type=ActivityType.PRACTICAL,
                                duration_hours=4,
                                learning_objectives=["Appliquer les principes de design", "Utiliser une imprimante 3D"],
                                resources_needed=["computer", "printer_3d"],
                                instructions="Utiliser un logiciel de CAO pour concevoir un objet utile, puis l'imprimer avec l'imprimante 3D."
                            )
                        ]
                    )
                ]
            ),
            Unit(
                unit_number=3,
                title="Impact sociétal des technologies",
                description="Analyse critique de l'impact des technologies sur la société, l'économie et l'environnement.",
                duration_hours=30,
                learning_expectations=[
                    "Analyser les impacts positifs et négatifs des technologies",
                    "Évaluer les enjeux éthiques liés aux technologies numériques",
                    "Proposer des solutions aux défis technologiques contemporains"
                ],
                overall_objectives=[
                    "Développer une pensée critique face aux technologies",
                    "Comprendre les responsabilités liées à l'innovation technologique"
                ],
                lessons=[
                    Lesson(
                        title="Éthique et intelligence artificielle",
                        description="Discussion sur les enjeux éthiques de l'IA et des algorithmes",
                        duration_hours=3,
                        learning_objectives=[
                            "Identifier les biais algorithmiques",
                            "Comprendre les enjeux de confidentialité"
                        ],
                        activities=[
                            Activity(
                                title="Débat sur l'IA en éducation",
                                description="Débat structuré sur l'utilisation de l'IA dans l'éducation",
                                type=ActivityType.DISCUSSION,
                                duration_hours=2,
                                learning_objectives=["Développer l'argumentation", "Analyser différentes perspectives"],
                                resources_needed=["audio_usb"],
                                instructions="Préparer et enregistrer un débat sur les avantages et risques de l'IA en éducation."
                            )
                        ]
                    )
                ]
            ),
            Unit(
                unit_number=4,
                title="Projet intégrateur et évaluation",
                description="Réalisation d'un projet intégrateur démontrant les apprentissages du cours.",
                duration_hours=25,
                learning_expectations=[
                    "Intégrer les connaissances acquises dans un projet concret",
                    "Démontrer les compétences en création numérique",
                    "Présenter et défendre son projet"
                ],
                overall_objectives=[
                    "Synthétiser les apprentissages du cours",
                    "Développer l'autonomie et la créativité"
                ],
                lessons=[
                    Lesson(
                        title="Développement du projet final",
                        description="Planification et réalisation du projet intégrateur",
                        duration_hours=15,
                        learning_objectives=[
                            "Planifier un projet complexe",
                            "Appliquer les compétences acquises"
                        ],
                        activities=[
                            Activity(
                                title="Projet innovation technologique",
                                description="Concevoir et présenter une solution technologique innovante",
                                type=ActivityType.PROJECT,
                                duration_hours=12,
                                learning_objectives=["Intégrer tous les apprentissages", "Présenter efficacement"],
                                resources_needed=["computer", "ipad", "printer_3d", "audio_usb"],
                                instructions="Développer une solution technologique innovante répondant à un besoin réel, en utilisant tous les équipements disponibles."
                            )
                        ]
                    )
                ]
            )
        ]
    )
    
    await db.courses.insert_one(icd201_course.dict())
    
    # Initialize default resources
    default_resources = [
        Resource(
            name="Ordinateurs de classe",
            type=ResourceType.COMPUTER,
            description="Ordinateurs Windows/Mac pour développement et recherche",
            available_quantity=25,
            total_quantity=25,
            specifications="Intel i5, 8GB RAM, Windows 11"
        ),
        Resource(
            name="iPad Pro",
            type=ResourceType.IPAD,
            description="Tablettes pour création numérique mobile",
            available_quantity=15,
            total_quantity=15,
            specifications="iPad Pro 11 pouces, Apple Pencil"
        ),
        Resource(
            name="Imprimante 3D Ender",
            type=ResourceType.PRINTER_3D,
            description="Imprimante 3D pour prototypage",
            available_quantity=2,
            total_quantity=2,
            specifications="Creality Ender 3 V2, volume 220x220x250mm"
        ),
        Resource(
            name="Dispositifs audio USB",
            type=ResourceType.AUDIO_USB,
            description="Microphones et casques USB pour enregistrement",
            available_quantity=10,
            total_quantity=10,
            specifications="Microphones Blue Yeti, Casques Sony MDR"
        )
    ]
    
    for resource in default_resources:
        await db.resources.insert_one(resource.dict())
    
    return {"message": "ICD201 curriculum initialized successfully with Ontario standards"}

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