from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


def now():
    return datetime.now(timezone.utc)


class Goal(Base):
    __tablename__ = "goals"
    id = Column(Integer, primary_key=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, default="")
    status = Column(String(50), default="created")  # created|planning|planned|running|awaiting_approval|completed|failed
    created_at = Column(DateTime, default=now)
    tasks = relationship("Task", back_populates="goal", cascade="all, delete-orphan")
    runs = relationship("AgentRun", back_populates="goal", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True)
    goal_id = Column(ForeignKey("goals.id"), nullable=False)
    title = Column(String(300), nullable=False)
    description = Column(Text, default="")
    assigned_agent = Column(String(80), default="planning")
    status = Column(String(50), default="pending")  # pending|running|completed|failed|awaiting_approval
    sort_order = Column(Integer, default=0)
    result = Column(Text, default="")
    created_at = Column(DateTime, default=now)
    goal = relationship("Goal", back_populates="tasks")


class AgentRun(Base):
    __tablename__ = "agent_runs"
    id = Column(Integer, primary_key=True)
    goal_id = Column(ForeignKey("goals.id"), nullable=False)
    agent_name = Column(String(80), nullable=False)
    status = Column(String(50), default="running")
    input_summary = Column(Text, default="")
    output_summary = Column(Text, default="")
    error = Column(Text, default="")
    started_at = Column(DateTime, default=now)
    finished_at = Column(DateTime, nullable=True)
    goal = relationship("Goal", back_populates="runs")
    tool_calls = relationship("ToolCall", back_populates="run", cascade="all, delete-orphan")


class ToolCall(Base):
    __tablename__ = "tool_calls"
    id = Column(Integer, primary_key=True)
    run_id = Column(ForeignKey("agent_runs.id"), nullable=False)
    tool_name = Column(String(120), nullable=False)
    arguments = Column(Text, default="")
    result_summary = Column(Text, default="")
    status = Column(String(50), default="completed")
    created_at = Column(DateTime, default=now)
    run = relationship("AgentRun", back_populates="tool_calls")


class Approval(Base):
    __tablename__ = "approvals"
    id = Column(Integer, primary_key=True)
    goal_id = Column(ForeignKey("goals.id"), nullable=False)
    action = Column(String(300), nullable=False)
    status = Column(String(50), default="pending")  # pending|approved|rejected
    created_at = Column(DateTime, default=now)
    decided_at = Column(DateTime, nullable=True)


class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True)
    goal_id = Column(ForeignKey("goals.id"), nullable=False)
    title = Column(String(300), nullable=False)
    content = Column(Text, default="")
    created_at = Column(DateTime, default=now)


class Memory(Base):
    __tablename__ = "memories"
    id = Column(Integer, primary_key=True)
    key = Column(String(200), nullable=False)
    value = Column(Text, default="")
    created_at = Column(DateTime, default=now)
