from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"
load_dotenv(ENV_FILE)




DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")

database_url = (
    f"postgresql://{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)


engine =  create_engine(database_url)

SessionLocal =  sessionmaker(
    bind=engine,
    autoflush= False,
    autocommit = False
)


def get_session():
    
    session = SessionLocal()

    try: 
        yield session

    finally:
        session.close()

if __name__=='__main__':
    with engine.connect() as connection:
        print("Database connected successfully!")
