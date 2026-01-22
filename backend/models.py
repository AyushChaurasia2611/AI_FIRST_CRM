from sqlalchemy import Column, Integer, String, Date
from db import Base


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_name = Column(String(255))
    date = Column(String(50))
    topics = Column(String(255))
    sentiment = Column(String(50))
    materials = Column(String(255))
    summary = Column(String(500))
    followup = Column(String(500))