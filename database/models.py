
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from database.db import Base


# 1. Company Table
class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    website = Column(String(500), nullable=False)
    description = Column(Text)
    industry = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)

    sources = relationship("Source", back_populates="company")
    signals = relationship("Signal", back_populates="company")
    reports = relationship("Report", back_populates="company")
    competitors = relationship("Competitor", back_populates="company")


# 2. Source Table
class Source(Base):
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"))
    name = Column(String(300))
    url = Column(String(1000), nullable=False)
    category = Column(String(100))
    reason = Column(Text)
    status = Column(String(50), default="pending")
    last_checked = Column(DateTime)

    company = relationship("Company", back_populates="sources")


# 3. Signal Table
class Signal(Base):
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"))
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=True)
    title = Column(String(500))
    content = Column(Text)
    category = Column(String(100))
    evidence_url = Column(String(1000))
    collected_at = Column(DateTime, default=datetime.utcnow)
    impact = Column(String(50))
    urgency = Column(String(50))
    priority = Column(String(50))

    company = relationship("Company", back_populates="signals")


# 4. Report Table
class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"))
    title = Column(String(300))
    content = Column(Text)
    report_type = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("Company", back_populates="reports")




class InterviewAnswer(Base):
    __tablename__ = "interview_answers"

    id = Column(Integer, primary_key=True, index=True)

    company_id = Column(
        Integer,
        ForeignKey("companies.id"),
        nullable=False
    )

    question_number = Column(Integer, nullable=False)

    question = Column(Text, nullable=False)

    answer = Column(Text, nullable=False)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    company = relationship("Company")


# 6. Competitor Table
class Competitor(Base):
    __tablename__ = "competitors"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    name = Column(String(300), nullable=False)
    website = Column(String(500), nullable=False)
    industry = Column(String(200))
    description = Column(Text)
    evidence_url = Column(String(1000), nullable=False)
    status = Column(String(50), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("Company", back_populates="competitors")


