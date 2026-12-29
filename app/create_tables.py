from app import models
from app.database import Base, engine

Base.metadata.create_all(engine)
print("Tables ready:", ", ".join(Base.metadata.tables))