from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routes import auth, flights, analytics, live_flights
app=FastAPI(title='Airlytics API',version='2.0.0',description='Airfare intelligence platform. Live fare search uses Ignav; flight status uses Aviationstack. CPI data is imported from official MoSPI publications.')
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://airlytics-ebon.vercel.app",
        "https://airlytics-arlvrc7iv-kanchan-projects.vercel.app",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.on_event('startup')
def startup(): init_db()
@app.get('/')
def root(): return {'message':'Welcome to Airlytics API','docs':'/docs','version':'2.0.0','live_fares':'Configure IGNAV_API_KEY.','cpi':'Import official MoSPI CPI 2024=100 observations and item weights.'}
@app.get('/health')
def health(): return {'status':'ok'}
app.include_router(auth.router,prefix='/api'); app.include_router(flights.router,prefix='/api'); app.include_router(analytics.router,prefix='/api'); app.include_router(live_flights.router,prefix='/api')
