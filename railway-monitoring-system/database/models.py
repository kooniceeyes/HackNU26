from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, Index, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from .connection import Base

class UserRole(enum.Enum):
    dispatcher = "dispatcher"
    driver = "driver"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    access_level = Column(Integer, default=1)

class Locomotive(Base):
    __tablename__ = "locomotives"
    id = Column(String, primary_key=True, index=True)
    type = Column(String, nullable=False)
    status = Column(String, default="active")
    
    telemetry = relationship("Telemetry", back_populates="locomotive", cascade="all, delete-orphan")
    ai_results = relationship("AIResult", back_populates="locomotive")
    events = relationship("Event", back_populates="locomotive")

class Telemetry(Base):
    __tablename__ = "telemetry"
    id = Column(Integer, primary_key=True, index=True)
    locomotive_id = Column(String, ForeignKey("locomotives.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    speed = Column(Float, nullable=False)
    temperature = Column(Float, nullable=False)
    oil_pressure = Column(Float, nullable=False)
    fuel_level = Column(Float, nullable=False)
    latitude = Column(Float)
    longitude = Column(Float)

    locomotive = relationship("Locomotive", back_populates="telemetry")

    __table_args__ = (
        Index("idx_telemetry_loco_time", "locomotive_id", "timestamp"),
    )

class AIResult(Base):
    __tablename__ = "ai_results"
    id = Column(Integer, primary_key=True, index=True)
    locomotive_id = Column(String, ForeignKey("locomotives.id"))
    timestamp = Column(DateTime, default=datetime.utcnow)
    analysis_type = Column(String, nullable=False)
    risk_score = Column(Float, nullable=False)
    recommendation = Column(Text)
    
    locomotive = relationship("Locomotive", back_populates="ai_results")

class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, index=True)
    locomotive_id = Column(String, ForeignKey("locomotives.id"))
    timestamp = Column(DateTime, default=datetime.utcnow)
    event_type = Column(String)
    severity = Column(String)
    description = Column(Text)
    
    locomotive = relationship("Locomotive", back_populates="events")
