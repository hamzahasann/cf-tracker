Codeforces Activity Visualizer - Design Document
1. Overview
The Codeforces Activity Visualizer is a web application that allows users to upload and visualize competitive programming activity data from Codeforces. The application provides insights into students' problem-solving patterns, rating changes, and contest participation through interactive visualizations.

Key Features
Data upload via JSON file
Student selection for individual or comparative analysis
Rating progression visualization
Daily activity calendar view
Problem tag frequency analysis
Contest participation history table
Date range filtering for data analysis
2. Architecture
2.1 Technology Stack
Backend: FastAPI (Python web framework)
Frontend: Streamlit (Python-based data visualization framework)
Data Processing: Pandas, NumPy
Visualization: Plotly, Matplotlib
Data Storage: File-based JSON storage
2.2 System Components
+------------------+       +------------------+       +------------------+
|                  |       |                  |       |                  |
|  Streamlit UI    | <---> |   FastAPI        | <---> |  Data Storage    |
|  (Frontend)      |       |   (Backend)      |       |  (JSON Files)    |
|                  |       |                  |       |                  |
+------------------+       +------------------+       +------------------+
3. Data Model
3.1 Core Data Structures

# Type definitions (equivalent to TypeScript types)
from typing import List, Dict, Optional
from pydantic import BaseModel
from datetime import datetime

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
    date_time: Optional[str] = None

class Student(BaseModel):
    name: str
    attempted: int
    solved: int
    avg_difficulty: float
    problems: List[Problem]
    freq_tags: Dict[str, int]
    freq_days: Dict[str, int]
    num_contests: int
    contest_result: List[ContestResult]

class DateRange(BaseModel):
    start_date: datetime
    end_date: datetime
3.2 Sample Data Format

[
  {
    "name": "StudentA",
    "attempted": 20,
    "solved": 15,
    "avg_difficulty": 1200,
    "problems": [
      {
        "contest_id": 1234,
        "index": "A",
        "name": "Problem Name",
        "rating": 800,
        "tags": ["implementation", "math"]
      }
    ],
    "freq_tags": {"implementation": 5, "math": 3, "greedy": 7},
    "freq_days": {"01-05": 3, "02-05": 2},
    "num_contests": 10,
    "contest_result": [
      {
        "contest_id": 1234,
        "name": "Codeforces Round #789",
        "old_rating": 1500,
        "new_rating": 1550,
        "rank": 3000,
        "date_time": "Apr 19 19:35"
      }
    ]
  }
]
4. Backend Implementation (FastAPI)
4.1 Project Structure
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py       # Pydantic models
│   ├── routers/
│   │   ├── __init__.py
│   │   └── data.py          # API endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   └── data_service.py  # Business logic
│   └── utils/
│       ├── __init__.py
│       └── data_utils.py    # Data processing utilities
├── data/
│   └── sample_data.json     # Sample data for testing
└── requirements.txt
4.2 API Endpoints

# app/routers/data.py

from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List
from ..models.schemas import Student
from ..services.data_service import process_data_file

router = APIRouter()

@router.post("/upload/", response_model=List[Student])
async def upload_data(file: UploadFile = File(...)):
    """Upload and process student data JSON file"""
    try:
        return await process_data_file(file)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/sample-data/", response_model=List[Student])
async def get_sample_data():
    """Get sample student data for demonstration"""
    return await load_sample_data()
4.3 Data Services

# app/services/data_service.py

import json
import pandas as pd
from fastapi import UploadFile
from ..models.schemas import Student
from ..utils.data_utils import validate_student_data

async def process_data_file(file: UploadFile) -> List[Student]:
    """Process the uploaded JSON file and return validated student data"""
    content = await file.read()
    try:
        data = json.loads(content)
        # Validate and convert to Student models
        students = [Student(**student_data) for student_data in data]
        return students
    except Exception as e:
        raise ValueError(f"Invalid data format: {str(e)}")

async def load_sample_data() -> List[Student]:
    """Load sample data for demonstration"""
    with open("data/sample_data.json", "r") as f:
        data = json.load(f)
    return [Student(**student_data) for student_data in data]
4.4 Utility Functions

# app/utils/data_utils.py

import pandas as pd
from typing import List, Dict
from ..models.schemas import Student, Problem, ContestResult

def generate_calendar_data(student: Student, start_date: str, end_date: str) -> List[Dict]:
    """Generate calendar data for activity visualization"""
    # Convert freq_days to DataFrame and filter by date range
    days = [{"date": day, "count": count} for day, count in student.freq_days.items()]
    df = pd.DataFrame(days)
    # Filter and process based on date range
    return df.to_dict(orient="records")

def get_rating_change_data(student: Student) -> List[Dict]:
    """Extract rating change data for visualization"""
    return [
        {
            "date": contest.contest_id,
            "rating": contest.new_rating,
            "contest_name": contest.name
        }
        for contest in student.contest_result
    ]
5. Frontend Implementation (Streamlit)
5.1 Project Structure
frontend/
├── app.py                     # Main Streamlit application
├── components/
│   ├── __init__.py
│   ├── activity_calendar.py   # Activity calendar visualization
│   ├── contest_table.py       # Contest results table
│   ├── rating_chart.py        # Rating progression chart
│   ├── sidebar.py             # Application sidebar with filters
│   ├── tag_frequency.py       # Tag frequency visualization
│   └── upload_screen.py       # Data upload screen
├── utils/
│   ├── __init__.py
│   └── data_utils.py          # Data processing utilities
└── requirements.txt
5.2 Main Application

# app.py

import streamlit as st
import requests
import pandas as pd
import json
from datetime import datetime, timedelta
from components.sidebar import render_sidebar
from components.rating_chart import render_rating_chart
from components.activity_calendar import render_activity_calendar
from components.tag_frequency import render_tag_frequency
from components.contest_table import render_contest_table
from components.upload_screen import render_upload_screen

# App configuration
st.set_page_config(
    page_title="Codeforces Activity Visualizer",
    page_icon="📊",
    layout="wide"
)

# App state
if "students" not in st.session_state:
    st.session_state.students = []
if "selected_students" not in st.session_state:
    st.session_state.selected_students = []
if "date_range" not in st.session_state:
    # Default to last 3 months
    end_date = datetime.now()
    start_date = end_date - timedelta(days=90)
    st.session_state.date_range = {
        "start_date": start_date,
        "end_date": end_date
    }
if "selected_tags" not in st.session_state:
    st.session_state.selected_tags = []

# App header
st.title("Codeforces Activity Visualizer")

# Main logic
if not st.session_state.students:
    # Show upload screen if no data is loaded
    render_upload_screen()
else:
    # Show dashboard with loaded data
    col1, col2 = st.columns([1, 3])
    
    # Sidebar with filters
    with col1:
        render_sidebar()
    
    # Main content area
    with col2:
        # Create tabs for different visualizations
        tab1, tab2, tab3, tab4 = st.tabs([
            "Rating Progression", 
            "Activity Calendar", 
            "Problem Tags", 
            "Contest History"
        ])
        
        with tab1:
            render_rating_chart(st.session_state.students, st.session_state.selected_students)
        
        with tab2:
            render_activity_calendar(
                st.session_state.students, 
                st.session_state.selected_students,
                st.session_state.date_range
            )
            
        with tab3:
            render_tag_frequency(
                st.session_state.students, 
                st.session_state.selected_students,
                st.session_state.selected_tags
            )
            
        with tab4:
            render_contest_table(st.session_state.students, st.session_state.selected_students)
5.3 Component Implementations
5.3.1 Sidebar Component

# components/sidebar.py

import streamlit as st
from datetime import datetime, timedelta

def render_sidebar():
    """Render the application sidebar with filters and controls"""
    st.sidebar.header("Filters")

    # Student selection
    available_students = [student.name for student in st.session_state.students]
    st.session_state.selected_students = st.sidebar.multiselect(
        "Select Students (max 2)",
        options=available_students,
        default=available_students[:min(2, len(available_students))],
        max_selections=2
    )

    # Date range selection
    st.sidebar.subheader("Date Range")
    col1, col2 = st.sidebar.columns(2)
    start_date = col1.date_input(
        "Start Date",
        value=st.session_state.date_range["start_date"]
    )
    end_date = col2.date_input(
        "End Date",
        value=st.session_state.date_range["end_date"]
    )
    st.session_state.date_range = {
        "start_date": start_date,
        "end_date": end_date
    }

    # Tag filter
    st.sidebar.subheader("Problem Tags")
    all_tags = set()
    for student in st.session_state.students:
        for tag in student.freq_tags.keys():
            all_tags.add(tag)
    
    st.session_state.selected_tags = st.sidebar.multiselect(
        "Filter by tags",
        options=sorted(list(all_tags)),
        default=[]
    )
    
    # Reset filters
    if st.sidebar.button("Reset Filters"):
        st.session_state.selected_students = available_students[:min(2, len(available_students))]
        st.session_state.date_range = {
            "start_date": datetime.now() - timedelta(days=90),
            "end_date": datetime.now()
        }
        st.session_state.selected_tags = []
5.3.2 Rating Chart Component

# components/rating_chart.py

import streamlit as st
import plotly.graph_objects as go
from typing import List
from utils.data_utils import get_rating_change_data

def render_rating_chart(students, selected_students):
    """Render the rating progression chart"""
    st.header("Rating Progression")
    
    if not selected_students:
        st.info("Select at least one student to view rating progression")
        return
    
    selected_students_data = [s for s in students if s.name in selected_students]
    
    # Create figure
    fig = go.Figure()
    
    # Prepare data for chart
    chart_data = []
    
    # Get all contest IDs across selected students
    all_contest_ids = set()
    for student in selected_students_data:
        rating_data = get_rating_change_data(student)
        for item in rating_data:
            all_contest_ids.add(item["date"])
    
    # Sort contest IDs chronologically
    sorted_contest_ids = sorted(list(all_contest_ids))
    
    # Colors for different students
    colors = ['#1976D2', '#9B59B6']
    
    for i, student in enumerate(selected_students_data):
        contests = student.contest_result
        x = [c.contest_id for c in contests if c.new_rating > 0]
        y = [c.new_rating for c in contests if c.new_rating > 0]
        
        # Add line for each student
        fig.add_trace(go.Scatter(
            x=x,
            y=y,
            mode='lines+markers',
            name=student.name,
            line=dict(color=colors[i % len(colors)], width=2),
            marker=dict(size=8)
        ))

    # Set layout
    fig.update_layout(
        title='Rating Changes Over Contests',
        xaxis_title='Contest ID',
        yaxis_title='Rating',
        hovermode='closest',
        height=500
    )
    
    # Display the chart
    st.plotly_chart(fig, use_container_width=True)
5.3.3 Activity Calendar Component

# components/activity_calendar.py

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime
from utils.data_utils import generate_calendar_data

def render_activity_calendar(students, selected_students, date_range):
    """Render the activity calendar visualization"""
    st.header("Daily Activity")
    
    if not selected_students:
        st.info("Select at least one student to view activity calendar")
        return
    
    selected_students_data = [s for s in students if s.name in selected_students]
    
    # Create figure
    fig = go.Figure()
    
    # Prepare data
    date_map = {}
    for student in selected_students_data:
        student_data = generate_calendar_data(student, date_range["start_date"], date_range["end_date"])
        
        for item in student_data:
            date_str = item["date"]
            if date_str not in date_map:
                date_map[date_str] = {"date": date_str}
            
            date_map[date_str][student.name] = item["count"]
    
    # Convert map to list and sort by date
    all_data = list(date_map.values())
    all_data.sort(key=lambda x: x["date"])
    
    # Convert to DataFrame for easier plotting
    df = pd.DataFrame(all_data)
    
    # Colors for different students
    colors = ['#1976D2', '#9B59B6']
    
    # Create a bar chart for each student
    for i, student in enumerate(selected_students_data):
        if student.name in df.columns:
            fig.add_trace(go.Bar(
                x=df["date"],
                y=df[student.name].fillna(0),
                name=student.name,
                marker_color=colors[i % len(colors)]
            ))
    
    # Set layout
    fig.update_layout(
        title='Number of Problems Solved Each Day',
        xaxis_title='Date (MM-DD)',
        yaxis_title='Problems Solved',
        barmode='group',
        height=500
    )
    
    # Display the chart
    st.plotly_chart(fig, use_container_width=True)
5.3.4 Tag Frequency Component

# components/tag_frequency.py

import streamlit as st
import plotly.graph_objects as go
import pandas as pd

def render_tag_frequency(students, selected_students, selected_tags):
    """Render tag frequency visualization"""
    st.header("Problem Tags")
    
    if not selected_students:
        st.info("Select at least one student to view tag distribution")
        return
    
    selected_students_data = [s for s in students if s.name in selected_students]
    
    # Combine tag data from all selected students
    tag_map = {}
    
    for student in selected_students_data:
        for tag, count in student.freq_tags.items():
            # Filter by selected tags if any
            if selected_tags and tag not in selected_tags:
                continue
                
            if tag not in tag_map:
                tag_map[tag] = {"tag": tag}
                
            tag_map[tag][student.name] = count
    
    # Convert map to list
    tag_data = list(tag_map.values())
    
    # Sort by total count and take top 10
    tag_data.sort(key=lambda x: sum([x.get(s.name, 0) for s in selected_students_data]), reverse=True)
    tag_data = tag_data[:10]
    
    if not tag_data:
        st.info("No tag data available for the selected students and filters")
        return
    
    # Create DataFrame for plotting
    df = pd.DataFrame(tag_data)
    
    # Create figure
    fig = go.Figure()
    
    # Colors for different students
    colors = ['#1976D2', '#9B59B6']
    
    # Create horizontal bar chart
    for i, student in enumerate(selected_students_data):
        if student.name in df.columns:
            fig.add_trace(go.Bar(
                y=df["tag"],
                x=df[student.name].fillna(0),
                name=student.name,
                orientation='h',
                marker_color=colors[i % len(colors)]
            ))
    
    # Set layout
    fig.update_layout(
        title='Frequency of Problem Tags',
        xaxis_title='Number of Problems',
        yaxis_title='Tag',
        barmode='group',
        height=500
    )
    
    # Display the chart
    st.plotly_chart(fig, use_container_width=True)
5.3.5 Contest Table Component

# components/contest_table.py

import streamlit as st
import pandas as pd

def render_contest_table(students, selected_students):
    """Render the contest participation table"""
    st.header("Contest Participation")
    
    if not selected_students or len(selected_students) != 1:
        st.info("Select exactly one student to view contest history")
        return
    
    selected_student = next((s for s in students if s.name == selected_students[0]), None)
    
    if not selected_student:
        return
    
    # Create DataFrame from contest results
    contest_data = selected_student.contest_result
    
    if not contest_data:
        st.info("No contest data available for this student")
        return
    
    # Convert to DataFrame
    df = pd.DataFrame([
        {
            "Contest ID": c.contest_id,
            "Name": c.name,
            "Date": c.date_time if hasattr(c, 'date_time') else "N/A",
            "Rank": c.rank,
            "Old Rating": c.old_rating if c.old_rating > 0 else "N/A",
            "New Rating": c.new_rating if c.new_rating > 0 else "N/A",
            "Change": get_rating_change_text(c.old_rating, c.new_rating)
        }
        for c in contest_data
    ])
    
    # Add sorting options
    sort_col = st.selectbox(
        "Sort by", 
        ["Contest ID", "Name", "Date", "Rank", "Old Rating", "New Rating"],
        index=0
    )
    
    sort_ascending = st.checkbox("Ascending Order", False)
    
    # Apply sorting
    df = df.sort_values(by=sort_col, ascending=sort_ascending)
    
    # Display the table
    st.dataframe(df, use_container_width=True)

def get_rating_change_text(old_rating, new_rating):
    """Format rating change text with color"""
    if old_rating == 0 and new_rating == 0:
        return "Unrated"
    if old_rating == 0:
        return f"+{new_rating}"
    
    change = new_rating - old_rating
    if change > 0:
        return f"+{change}"
    return str(change)
5.3.6 Upload Screen Component

# components/upload_screen.py

import streamlit as st
import json
import requests
from io import BytesIO

def render_upload_screen():
    """Render the data upload screen"""
    st.header("Upload Your Data")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.write("""
        Welcome to the Codeforces Activity Visualizer! 
        
        This tool helps you analyze competitive programming activity on Codeforces.
        Upload your data file to get started or use the sample data.
        """)
        
        uploaded_file = st.file_uploader(
            "Upload data.json file", 
            type=["json"],
            help="Upload a JSON file containing Codeforces activity data"
        )
        
        if uploaded_file is not None:
            try:
                # Process the uploaded JSON file
                data = json.load(uploaded_file)
                st.session_state.students = data
                st.success(f"Successfully loaded data for {len(data)} students!")
                st.rerun()
            except Exception as e:
                st.error(f"Error loading file: {str(e)}")
                st.error("Please make sure it's a valid JSON file with the correct structure")
    
    with col2:
        st.markdown("### 📊 Sample Data")
        if st.button("Use Sample Data"):
            try:
                # Load sample data
                with open("data/sample_data.json", "r") as f:
                    sample_data = json.load(f)
                st.session_state.students = sample_data
                st.success("Sample data loaded successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"Error loading sample data: {str(e)}")
5.4 Data Utilities

# utils/data_utils.py

from datetime import datetime
import pandas as pd
from typing import List, Dict, Any

def generate_calendar_data(student: Dict, start_date: datetime, end_date: datetime) -> List[Dict]:
    """Generate calendar data for activity visualization"""
    result = []
    
    for day_key, count in student["freq_days"].items():
        try:
            # Parse the day-month format
            day, month = map(int, day_key.split('-'))
            
            # Create a datetime object for comparison (use current year)
            current_year = datetime.now().year
            date = datetime(current_year, month, day)
            
            # Skip if outside the date range
            if date < start_date or date > end_date:
                continue
                
            # Format as MM-DD for consistency
            formatted_date = f"{month:02d}-{day:02d}"
            
            result.append({
                "date": formatted_date,
                "count": count
            })
        except (ValueError, IndexError):
            # Skip invalid date formats
            continue
            
    return result

def get_rating_change_data(student: Dict) -> List[Dict]:
    """Extract rating change data for visualization"""
    return [
        {
            "date": contest["contest_id"],
            "rating": contest["new_rating"],
            "contest_name": contest["name"],
            "date_time": contest.get("date_time")
        }
        for contest in student["contest_result"]
        if contest["new_rating"] > 0
    ]

def calculate_student_statistics(students: List[Dict]) -> Dict[str, Any]:
    """Calculate various statistics for the students"""
    stats = {
        "total_students": len(students),
        "total_problems_solved": sum(s["solved"] for s in students),
        "avg_rating": sum(s["avg_difficulty"] for s in students) / len(students) if students else 0,
        "max_problems": max(s["solved"] for s in students) if students else 0,
        "min_problems": min(s["solved"] for s in students) if students else 0
    }
    
    # Find most frequent tags across all students
    tag_counts = {}
    for student in students:
        for tag, count in student["freq_tags"].items():
            if tag in tag_counts:
                tag_counts[tag] += count
            else:
                tag_counts[tag] = count
                
    # Get top 5 tags
    top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    stats["top_tags"] = [{"tag": tag, "count": count} for tag, count in top_tags]
    
    return stats
6. Deployment
6.1 Docker Configuration

# Dockerfile
FROM python:3.9-slim

WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port for FastAPI
EXPOSE 8000

# Command to run both services
CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 & streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0"]
6.2 Docker Compose for Local Development

# docker-compose.yml
version: '3'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  frontend:
    build: ./frontend
    ports:
      - "8501:8501"
    volumes:
      - ./frontend:/app
    command: streamlit run app.py --server.port 8501 --server.address 0.0.0.0
    environment:
      - BACKEND_URL=http://backend:8000
    depends_on:
      - backend
7. Testing Strategy
7.1 Backend Tests
Using pytest for testing FastAPI endpoints and services:


# backend/tests/test_data_service.py
import pytest
from fastapi.testclient import TestClient
from app.main import app
import json

client = TestClient(app)

def test_sample_data_endpoint():
    response = client.get("/sample-data/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    
    # Check structure
    student = data[0]
    assert "name" in student
    assert "problems" in student
    assert "freq_tags" in student
    
def test_upload_invalid_data():
    # Test with invalid JSON
    response = client.post(
        "/upload/",
        files={"file": ("data.json", b"invalid json", "application/json")}
    )
    assert response.status_code == 400
7.2 Frontend Tests
Using pytest with Streamlit testing utilities:


# frontend/tests/test_app.py
import pytest
from unittest.mock import patch, MagicMock
import streamlit as st
import sys
import os

# Path manipulation to import app modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Mock Streamlit
@pytest.fixture
def mock_streamlit():
    with patch('streamlit.sidebar'):
        with patch('streamlit.title'):
            yield

def test_app_initialization(mock_streamlit):
    # Import app after mocking
    import app
    
    # Check session state initialization
    assert "students" in st.session_state
    assert "selected_students" in st.session_state
    assert "date_range" in st.session_state
8. CI/CD Pipeline
8.1 GitHub Actions Workflow

# .github/workflows/ci_cd.yml
name: CI/CD

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.9
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          if [ -f requirements.txt ]; then pip install -r requirements.txt; fi
          pip install pytest
      - name: Lint with flake8
        run: |
          pip install flake8
          flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
      - name: Test with pytest
        run: |
          pytest

  deploy:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Deploy to server
        uses: appleboy/ssh-action@master
        with:
          host: ${{ secrets.HOST }}
          username: ${{ secrets.USERNAME }}
          key: ${{ secrets.SSH_KEY }}
          script: |
            cd /path/to/deployment
            git pull
            docker-compose down
            docker-compose up -d --build
9. Conclusion
This design document outlines a comprehensive FastAPI + Streamlit implementation of the Codeforces Activity Visualizer. The architecture separates backend data processing concerns from frontend visualization, while maintaining a cohesive user experience. The application can be deployed as either a standalone Streamlit app or as a full-stack application with separate backend and frontend components.

By following this design, developers can create an efficient, maintainable, and extendable system for visualizing and analyzing competitive programming activity data from Codeforces.