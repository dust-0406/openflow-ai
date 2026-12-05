
from pydantic import BaseModel, Field


class TaskInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class TaskStatusInput(BaseModel):
    done: bool


class SummaryRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class WorkflowRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
