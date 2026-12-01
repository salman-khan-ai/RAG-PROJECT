from fastapi  import FastAPI
from app.api.v1 import router
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()

app.include_router(router.api_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)