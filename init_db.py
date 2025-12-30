from backend.database import engine
from backend import models_db

def init_db():
    models_db.Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")

if __name__ == "__main__":
    init_db()
