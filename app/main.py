from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import json
import os
from typing import List
from pydantic import BaseModel
from datetime import datetime

# Make sure the app directory exists
os.makedirs(os.path.dirname(__file__), exist_ok=True)

app = FastAPI(title="Codeforces Activity Visualizer API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Problem(BaseModel):
    contest_id: int
    index: str
    name: str
    rating: int
    tags: List[str]

class ContestResult(BaseModel):
    contest_id: int
    name: str
    old_rating: int
    new_rating: int
    rank: int
    date_time: str = None

class Student(BaseModel):
    handle: str
    stats: dict

class DateRange(BaseModel):
    start_date: datetime
    end_date: datetime

@app.get("/")
async def root():
    return {"message": "Welcome to Codeforces Activity Visualizer API"}

@app.post("/upload/")
async def upload_data(file: UploadFile = File(...)):
    """Upload and process student data JSON file"""
    try:
        content = await file.read()
        data = json.loads(content)
        return data
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid data format: {str(e)}")

@app.get("/sample-data/")
async def get_sample_data():
    """Get sample student data for demonstration"""
    try:
        with open("data.json", "r") as f:
            data = json.load(f)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading sample data: {str(e)}")

@app.get("/students/")
async def get_students():
    """Get list of all students"""
    try:
        with open("data.json", "r") as f:
            data = json.load(f)
        return [student["handle"] for student in data]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading student data: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 