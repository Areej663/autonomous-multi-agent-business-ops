from datetime import datetime

from pydantic import BaseModel


class GoalCreate(BaseModel):
    title: str
    description: str = ""


class TaskOut(BaseModel):
    id: int
    title: str
    description: str
    assigned_agent: str
    status: str
    sort_order: int

    class Config:
        from_attributes = True


class RunOut(BaseModel):
    id: int
    agent_name: str
    status: str
    output_summary: str
    error: str
    started_at: datetime

    class Config:
        from_attributes = True


class GoalOut(BaseModel):
    id: int
    title: str
    description: str
    status: str
    created_at: datetime
    tasks: list[TaskOut] = []
    runs: list[RunOut] = []

    class Config:
        from_attributes = True
