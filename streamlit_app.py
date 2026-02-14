import streamlit as st
import requests
import pandas as pd
import json
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
import calendar
from datetime import datetime, timedelta
import os
import io
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import tempfile
import csv
from reportlab.platypus.frames import Frame
from reportlab.platypus.doctemplate import PageTemplate, BaseDocTemplate
from urllib.parse import urlencode
# Import process functions
from process import process, load_submissions, load_contest_data, convert_to_unix_time

# App configuration
st.set_page_config(
    page_title="Codeforces Activity Visualizer",
    page_icon="🏆",
    layout="wide"
)

# Custom CSS for larger fonts
st.markdown("""
<style>
    html, body, [class*="st-"] {
        font-size: 18px !important;
    }
    h1 {
        font-size: 3rem !important;
    }
    h2 {
        font-size: 2.5rem !important; 
    }
    h3 {
        font-size: 2rem !important;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 20px !important;
    }
    .stDataFrame {
        font-size: 18px !important;
    }
    .stSelectbox label, .stMultiSelect label {
        font-size: 20px !important;
    }
    button {
        font-size: 18px !important;
    }
    .css-1p4d2ac-StyledTable {
        font-size: 18px;
    }
</style>
""", unsafe_allow_html=True)

# FastAPI backend URL
BACKEND_URL = "http://localhost:8000"

# Helper function to load data from local file
def load_data_from_file(file_path):
    try:
        with open(file_path, "r") as f:
            return json.load(f)
    except Exception as e:
        st.warning(f"Could not load data from {file_path}: {str(e)}")
        return None

# Helper function to filter and recalculate stats based on date range
def recalculate_stats(original_data, start_date, end_date):
    # Convert dates to Unix timestamps
    start_timestamp = convert_to_unix_time(start_date.strftime("%Y-%m-%d %H:%M:%S"))
    # Set end time to end of day (23:59:59) to include the entire end day
    end_timestamp = convert_to_unix_time(end_date.strftime("%Y-%m-%d %H:%M:%S").replace("00:00:00", "23:59:59"))
    
    updated_data = []
    for user in original_data:
        handle = user["handle"]
        # Load and filter submissions based on date range
        submission_data = load_submissions(handle, start_timestamp, end_timestamp)
        # Load contest data
        contest_data = load_contest_data(handle)
        # Process the filtered data
        stats = process(submission_data, contest_data)
        # Create updated user object
        updated_user = {
            "handle": handle,
            "stats": stats.model_dump()
        }
        updated_data.append(updated_user)
    
    return updated_data

# App state
if "raw_student_data" not in st.session_state:
    st.session_state.raw_student_data = []
    # Try to load data.json from current directory automatically
    default_data = load_data_from_file("data.json")
    if default_data:
        st.session_state.raw_student_data = default_data
        st.session_state.students = default_data
else:
    # We already have the raw data loaded
    if "students" not in st.session_state:
        st.session_state.students = st.session_state.raw_student_data

# Initialize filters from URL parameters
def init_filters_from_url():
    """Initialize filters from URL query parameters if present"""
    query_params = st.query_params
    
    # Initialize date range from URL if available
    if "start_date" in query_params and "end_date" in query_params:
        try:
            start_date = datetime.strptime(query_params["start_date"], "%Y-%m-%d").date()
            end_date = datetime.strptime(query_params["end_date"], "%Y-%m-%d").date()
            
            # Update session state
            st.session_state.date_range = {
                "start_date": start_date,
                "end_date": end_date
            }
            
            # If we have data, recalculate with the new date range
            if "raw_student_data" in st.session_state and st.session_state.raw_student_data:
                st.session_state.students = recalculate_stats(
                    st.session_state.raw_student_data,
                    start_date,
                    end_date
                )
        except:
            # If parsing fails, use default date range
            if "date_range" not in st.session_state:
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=90)
                st.session_state.date_range = {
                    "start_date": start_date,
                    "end_date": end_date
                }
    
    # Initialize selected students if in URL
    if "students" in query_params and query_params["students"]:
        selected_students = query_params["students"].split(",")
        # Will be applied if the students are available in the data
        st.session_state.url_selected_students = selected_students
    
    # Initialize selected tags if in URL
    if "tags" in query_params and query_params["tags"]:
        selected_tags = query_params["tags"].split(",")
        st.session_state.selected_tags = selected_tags

# Initialize filters from URL parameters before creating other session state variables
init_filters_from_url()

if "selected_students" not in st.session_state:
    st.session_state.selected_students = []
    # Apply URL selected students if available
    if "url_selected_students" in st.session_state and st.session_state.students:
        available_handles = [s["handle"] for s in st.session_state.students]
        st.session_state.selected_students = [
            s for s in st.session_state.url_selected_students 
            if s in available_handles
        ]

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
if "comparison_mode" not in st.session_state:
    st.session_state.comparison_mode = False

# App header
st.title("Codeforces Activity Visualizer")

# Utility functions for visualization
def generate_calendar_data(student, start_date, end_date):
    """Generate calendar data for activity visualization directly from freq_days"""
    result = []
    
    for day_key, count in student["stats"]["freq_days"].items():
        try:
            # Parse the day-month format from "DD MM" (example: "05 05" for May 5)
            parts = day_key.split()
            if len(parts) != 2:
                raise RuntimeError(f"Invalid date format: {day_key}")
                continue 
            
            day, month = map(int, parts)
            
            # Create a datetime object for comparison (use current year)
            current_year = datetime.now().year
            date = datetime(current_year, month, day)
            
            # Skip if outside the date range
            if date.date() < start_date or date.date() > end_date:
                continue
                
            # Keep the original format from freq_days
            result.append({
                "date": day_key,  # Keep exactly as it is in freq_days
                "day": day,
                "month": month,
                "datetime": date,
                "count": count
            })
        except (ValueError, IndexError) as e:
            # Skip invalid date formats
            print(f"Error parsing date {day_key}: {e}")
            continue
    bfor 
    print(result)
    return result

def get_rating_change_data(student):
    """Extract rating change data for visualization"""
    return [
        {
            "date": contest.get("date_time", ""),
            "rating": contest["new_rating"],
            "contest_name": contest["name"],
            "contest_id": contest["contest_id"]
        }
        for contest in student["stats"]["contest_result"]
        if contest["new_rating"] > 0
    ]

# Sidebar for filters and controls
def render_sidebar():
    st.sidebar.header("Students")
    
    available_students = [student["handle"] for student in st.session_state.students]
    
    # Add Export to PDF button at the top of the sidebar
    if st.sidebar.button("Export to PDF"):
        if st.session_state.students:
            pdf_buffer = generate_student_pdf(st.session_state.students)
            st.sidebar.download_button(
                label="Download PDF Report",
                data=pdf_buffer,
                file_name="codeforces_report.pdf",
                mime="application/pdf",
                help="Your browser may show a warning about this download being 'unsafe'. This is normal for dynamically generated files and the PDF is safe to download."
            )
            st.sidebar.info("Note: Your browser may mark the download as 'unsafe' because it's dynamically generated. This is normal and the file is safe to download.")
        else:
            st.sidebar.warning("No student data to export")
    
    # Toggle for comparison mode
    st.session_state.comparison_mode = st.sidebar.checkbox("Comparison Mode", st.session_state.comparison_mode)
    
    # Student selection with previous selection maintained
    if st.session_state.comparison_mode:
        # In comparison mode, allow selecting up to 2 students
        st.session_state.selected_students = st.sidebar.multiselect(
            "Select up to 2 students to compare",
            options=available_students,
            default=st.session_state.selected_students,
            max_selections=2
        )
    else:
        # In single mode, only allow selecting 1 student with radio buttons
        if available_students:
            # Find index of selected student if any
            default_index = 0
            if st.session_state.selected_students:
                try:
                    default_index = available_students.index(st.session_state.selected_students[0])
                except:
                    default_index = 0
            
            selected_student = st.sidebar.radio(
                "Select a student",
                options=available_students,
                index=default_index
            )
            st.session_state.selected_students = [selected_student] if selected_student else []
    
    # Filter section
    st.sidebar.header("Filters")
    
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
    
    # Check if date range has changed
    date_changed = (start_date != st.session_state.date_range["start_date"] or 
                    end_date != st.session_state.date_range["end_date"])
    
    st.session_state.date_range = {
        "start_date": start_date,
        "end_date": end_date
    }
    
    # Recalculate stats if date range changed
    if date_changed and st.session_state.raw_student_data:
        # Show loading message
        with st.sidebar:
            with st.spinner("Recalculating stats..."):
                st.session_state.students = recalculate_stats(
                    st.session_state.raw_student_data,
                    start_date,
                    end_date
                )
    
    # Tag filter
    st.sidebar.subheader("Problem Tags")
    all_tags = set()
    for student in st.session_state.students:
        for tag in student["stats"]["freq_tags"].keys():
            all_tags.add(tag)
    
    st.session_state.selected_tags = st.sidebar.multiselect(
        "Filter by tags",
        options=sorted(list(all_tags)),
        default=st.session_state.selected_tags
    )
    
    # Share current filters button
    if st.sidebar.button("📋 Share Filter Settings"):
        # Update URL with current filters
        update_url_with_filters(
            start_date, 
            end_date, 
            st.session_state.selected_students,
            st.session_state.selected_tags
        )
        
        # Get the current URL
        share_url = st._get_current_page_name()
        
        # Show copyable URL
        st.sidebar.success("URL updated with filter settings!")
        st.sidebar.code(share_url, language=None)
        st.sidebar.info("Copy the URL from your browser's address bar to share these date and tag filters.")
    
    # Reset filters
    if st.sidebar.button("Reset Filters"):
        st.session_state.date_range = {
            "start_date": datetime.now().date() - timedelta(days=90),
            "end_date": datetime.now().date()
        }
        st.session_state.selected_tags = []
        # Clear URL parameters
        st.query_params.clear()
        
        # Recalculate with default date range
        if st.session_state.raw_student_data:
            with st.sidebar:
                with st.spinner("Resetting stats..."):
                    st.session_state.students = recalculate_stats(
                        st.session_state.raw_student_data,
                        st.session_state.date_range["start_date"],
                        st.session_state.date_range["end_date"]
                    )
        
        st.rerun()
    
    # Update URL if date range or selection changed (only for filters, not students)
    if date_changed or "just_loaded" not in st.session_state:
        # Mark that we've done the initial load to avoid infinite loops
        st.session_state.just_loaded = True
        update_url_with_filters(
            start_date, 
            end_date, 
            st.session_state.selected_students,
            st.session_state.selected_tags
        )

# Upload screen for data
def render_upload_screen():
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
                # Parse the uploaded JSON
                uploaded_data = json.load(uploaded_file)
                
                # Store the raw data for recalculation
                st.session_state.raw_student_data = uploaded_data
                
                # Initialize students with the current date range
                st.session_state.students = recalculate_stats(
                    uploaded_data,
                    st.session_state.date_range["start_date"],
                    st.session_state.date_range["end_date"]
                )
                
                st.success(f"Successfully loaded data for {len(st.session_state.students)} students!")
                st.rerun()
            except Exception as e:
                st.error(f"Error loading file: {str(e)}")
                st.error("Please make sure it's a valid JSON file with the correct structure")
    
    with col2:
        st.markdown("### 📊 Sample Data")
        if st.button("Use Sample Data"):
            try:
                # Try to load local file
                with open("data.json", "r") as f:
                    raw_data = json.load(f)
                    
                # Store the raw data for recalculation
                st.session_state.raw_student_data = raw_data
                
                # Initialize students with the current date range
                st.session_state.students = recalculate_stats(
                    raw_data,
                    st.session_state.date_range["start_date"],
                    st.session_state.date_range["end_date"]
                )
                
                st.success("Sample data loaded successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"Error loading sample data: {str(e)}")

# Visualization components
def render_rating_chart(students, selected_student_handles):
    """Render the rating progression chart"""
    st.subheader("Rating Progression")
    
    if not selected_student_handles:
        st.info("Select at least one student to view rating progression")
        return
    
    selected_students = [s for s in students if s["handle"] in selected_student_handles]
    
    # Create figure
    fig = go.Figure()
    
    # Colors for different students
    colors = ['#1976D2', '#9B59B6']
    
    for i, student in enumerate(selected_students):
        contest_data = get_rating_change_data(student)
        
        # Sort by date - parse the full date, not just month
        try:
            # Try to parse the complete date with day and month
            contest_data.sort(key=lambda x: datetime.strptime(x["date"], "%b/%d/%Y") if x["date"] else "")
        except:
            try:
                # Fallback to month and day if year isn't present
                contest_data.sort(key=lambda x: datetime.strptime(x["date"], "%b %d") if x["date"] else "")
            except:
                pass  # If date sorting fails, use the original order
        
        # Use full date for x-axis, not just month
        x = [c["date"] if c["date"] else f"Contest {c['contest_id']}" for c in contest_data]
        y = [c["rating"] for c in contest_data]
        
        # Add line for each student
        fig.add_trace(go.Scatter(
            x=x,
            y=y,
            mode='lines+markers',
            name=student["handle"],
            line=dict(color=colors[i % len(colors)], width=2),
            marker=dict(size=8),
            hovertemplate='%{x}<br>Rating: %{y}<extra></extra>'
        ))

    # Set layout
    fig.update_layout(
        title=dict(
            text='Rating Changes Over Time',
            font=dict(size=24)
        ),
        xaxis_title='Date',
        yaxis_title='Rating',
        xaxis=dict(
            title_font=dict(size=20),
            tickfont=dict(size=16),
            tickangle=45  # Angle the date labels for better readability
        ),
        yaxis=dict(
            title_font=dict(size=20),
            tickfont=dict(size=16)
        ),
        hovermode='closest',
        height=450,
        legend=dict(
            font=dict(size=16)
        ),
        margin=dict(b=100)  # Add bottom margin for angled date labels
    )
    
    # Display the chart
    st.plotly_chart(fig, use_container_width=True)

def render_activity_heatmap(students, selected_student_handles, date_range):
    """Render the activity calendar visualization as a month calendar heatmap"""
    st.subheader("Daily Activity")
    
    if not selected_student_handles:
        st.info("Select at least one student to view activity calendar")
        return
    
    if len(selected_student_handles) > 1:
        st.warning("Activity heatmap shows data for the first selected student only")
    
    selected_student = next((s for s in students if s["handle"] == selected_student_handles[0]), None)
    
    if not selected_student:
        return
    
    # Get calendar data directly from freq_days
    calendar_data = generate_calendar_data(selected_student, date_range["start_date"], date_range["end_date"])
    
    if not calendar_data:
        st.info("No activity data found for the selected date range")
        return
    
    # Create a complete date range for the heatmap
    start = date_range["start_date"]
    end = date_range["end_date"]
    
    # Determine months in the range
    current_month = start.replace(day=1)
    end_month = end.replace(day=1)
    months = []
    
    while current_month <= end_month:
        months.append(current_month)
        # Move to first day of next month
        if current_month.month == 12:
            current_month = current_month.replace(year=current_month.year + 1, month=1)
        else:
            current_month = current_month.replace(month=current_month.month + 1)
    
    # Create tabs for each month
    month_tabs = st.tabs([month.strftime("%B %Y") for month in months])
    
    # Process each month
    for i, month_date in enumerate(months):
        with month_tabs[i]:
            # Create a dataframe for this month
            month_data = []
            
            # Get first day of month and determine the day of week it starts on
            first_day = month_date
            first_weekday = first_day.weekday()
            
            # Get the number of days in this month
            if month_date.month == 12:
                next_month = month_date.replace(year=month_date.year + 1, month=1)
            else:
                next_month = month_date.replace(month=month_date.month + 1)
            
            num_days = (next_month - first_day).days
            
            # Create grid for the month (6 weeks x 7 days)
            # First, pad with empty cells until the first day of month
            for pad in range(first_weekday):
                month_data.append({
                    "week": 0,
                    "day": pad,
                    "date": None,
                    "count": None
                })
            
            # Then add actual days
            current_week = 0
            for day in range(1, num_days + 1):
                current_date = month_date.replace(day=day)
                
                # Skip if outside the selected date range
                if current_date < start or current_date > end:
                    continue
                
                weekday = current_date.weekday()
                
                # Advance to next week if we reach Sunday
                if weekday == 0 and day > 1:
                    current_week += 1
                
                # Get count for this day by matching in "DD MM" format from freq_days
                day_key = f"{day:02d} {month_date.month:02d}"
                count = 0
                
                # Find matching entry in calendar_data
                for entry in calendar_data:
                    if entry["date"] == day_key:
                        count = entry["count"]
                        break
                
                month_data.append({
                    "week": current_week,
                    "day": weekday,
                    "date": current_date,
                    "day_num": day,
                    "count": count,
                    # Add category for coloring
                    "color_category": 0 if count == 0 else (
                                       1 if count <= 2 else (
                                       2 if count <= 4 else 3))
                })
            
            # Convert to dataframe
            df = pd.DataFrame(month_data)
            
            # Only proceed if we have data for this month within the range
            if df[df["date"].notnull()].empty:
                st.info(f"No data in selected range for {month_date.strftime('%B %Y')}")
                continue
            
            # Create a pivot table for heatmap (week x day of week)
            if not df.empty and "week" in df.columns and "day" in df.columns:
                # Pivot for the count values (for hover text)
                pivot_count = df.pivot_table(
                    index="week", 
                    columns="day",
                    values="count",
                    aggfunc="sum"
                ).fillna(0)
                
                # Pivot for the color category (for display)
                pivot_color = df.pivot_table(
                    index="week", 
                    columns="day",
                    values="color_category",
                    aggfunc="max"
                ).fillna(0)
                
                # Create annotation text with day numbers (larger size)
                annotations = []
                for row_idx, row in df.iterrows():
                    if pd.notnull(row["date"]):
                        # Format day as integer (no decimals)
                        day_text = str(int(row["day_num"]))
                        annotations.append({
                            "x": row["day"],
                            "y": row["week"],
                            "text": day_text,
                            "showarrow": False,
                            "font": {"size": 22, "color": "black", "family": "Arial, sans-serif", "weight": "bold"}
                        })
                
                # Create the heatmap with exactly 4 colors (0, 1-2, 3-4, 5+)
                fig = go.Figure(data=go.Heatmap(
                    z=pivot_color.values if not pivot_color.empty else [[0]],
                    colorscale=[
                        [0, '#ebedf0'],      # 0: Grey
                        [0.25, '#ebedf0'],
                        [0.25, '#9be9a8'],   # 1: Light green (1-2 problems)
                        [0.5, '#9be9a8'],
                        [0.5, '#40c463'],    # 2: Medium green (3-4 problems)
                        [0.75, '#40c463'],
                        [0.75, '#216e39'],   # 3: Dark green (5+ problems)
                        [1.0, '#216e39']
                    ],
                    showscale=True,
                    # Show count in hovertext - Fix the hover template
                    customdata=pivot_count.values,
                    hovertemplate='Problems solved: %{customdata}<extra></extra>',
                    colorbar=dict(
                        title="Problems",
                        tickvals=[0, 1, 2, 3],
                        ticktext=["0", "1-2", "3-4", "5+"],
                        tickfont=dict(size=16),
                        title_font=dict(size=18)
                    ),
                    zmin=0,
                    zmax=3
                ))
                
                # Add day numbers as annotations
                fig.update_layout(annotations=annotations)
                
                # Update layout
                fig.update_layout(
                    title=dict(
                        text=f"Activity Calendar: {month_date.strftime('%B %Y')}",
                        font=dict(size=24)
                    ),
                    height=450,
                    xaxis=dict(
                        tickvals=list(range(7)),
                        ticktext=[calendar.day_abbr[i] for i in range(7)],
                        title="Day of Week",
                        title_font=dict(size=20),
                        tickfont=dict(size=18)
                    ),
                    yaxis=dict(
                        tickvals=list(range(6)),
                        ticktext=["Week " + str(i+1) for i in range(6)],
                        title="Week of Month",
                        title_font=dict(size=20),
                        tickfont=dict(size=18)
                    ),
                    margin=dict(l=40, r=40, t=80, b=40)
                )
                
                # Display the chart
                st.plotly_chart(fig, use_container_width=True)
                
    # Display a table for the entire selected period
    st.write("Activity for the entire selected period:")
    
    # Create a DataFrame with all days in the selected period
    all_days_data = []
    
    # Generate list of all days in the date range
    current_date = start
    while current_date <= end:
        day_key = current_date.strftime("%d %m")  # Format as "DD MM"
        
        # Find if there's activity on this day
        count = 0
        for entry in calendar_data:
            if entry["date"] == day_key:
                count = entry["count"]
                break
        
        all_days_data.append({
            "Date": current_date.strftime("%Y-%m-%d"),
            "Day": current_date.strftime("%A"),
            "Problems Solved": count
        })
        
        # Move to next day
        current_date += timedelta(days=1)
    
    # Convert to DataFrame and display
    if all_days_data:
        df_all_days = pd.DataFrame(all_days_data)
        st.dataframe(
            df_all_days.sort_values("Date"),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No activity data available for the selected period")

def render_tag_frequency(students, selected_student_handles, selected_tags):
    """Render tag frequency visualization"""
    st.subheader("Problem Tags")
    
    if not selected_student_handles:
        st.info("Select at least one student to view tag distribution")
        return
    
    selected_students = [s for s in students if s["handle"] in selected_student_handles]
    
    # Combine tag data from all selected students
    tag_map = {}
    for student in selected_students:
        for tag, count in student["stats"]["freq_tags"].items():
            # Filter by selected tags if any
            if selected_tags and tag not in selected_tags:
                continue
                
            if tag not in tag_map:
                tag_map[tag] = {"tag": tag}
                
            tag_map[tag][student["handle"]] = count
    
    # Convert map to list
    tag_data = list(tag_map.values())
    
    # Sort by total count and take top 10
    tag_data.sort(key=lambda x: sum([x.get(s["handle"], 0) for s in selected_students]), reverse=True)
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
    for i, student in enumerate(selected_students):
        if student["handle"] in df.columns:
            fig.add_trace(go.Bar(
                y=df["tag"],
                x=df[student["handle"]].fillna(0),
                name=student["handle"],
                orientation='h',
                marker_color=colors[i % len(colors)]
            ))
    
    # Set layout
    fig.update_layout(
        title=dict(
            text='Frequency of Problem Tags',
            font=dict(size=24)
        ),
        xaxis_title='Number of Problems',
        yaxis_title='Tag',
        xaxis=dict(
            title_font=dict(size=20),
            tickfont=dict(size=16)
        ),
        yaxis=dict(
            title_font=dict(size=20),
            tickfont=dict(size=16)
        ),
        barmode='group',
        height=450,
        legend=dict(
            font=dict(size=16)
        )
    )
    
    # Display the chart
    st.plotly_chart(fig, use_container_width=True)

def render_contest_table(students, selected_student_handles):
    """Render the contest participation table"""
    st.subheader("Contest Participation")
    
    if not selected_student_handles:
        st.info("Select at least one student to view contest history")
        return
    
    if len(selected_student_handles) > 1:
        st.warning("Contest table shows data for the first selected student only")
    
    selected_student = next((s for s in students if s["handle"] == selected_student_handles[0]), None)
    
    if not selected_student:
        return
    
    # Create DataFrame from contest results
    contest_data = selected_student["stats"]["contest_result"]
    
    if not contest_data:
        st.info("No contest data available for this student")
        return
    
    # Convert to DataFrame
    df = pd.DataFrame([
        {
            "Contest ID": c["contest_id"],
            "Name": c["name"],
            "Date": c.get("date_time", "N/A"),
            "Rank": c["rank"],
            "Old Rating": c["old_rating"] if c["old_rating"] > 0 else "N/A",
            "New Rating": c["new_rating"] if c["new_rating"] > 0 else "N/A",
            "Change": get_rating_change_text(c["old_rating"], c["new_rating"])
        }
        for c in contest_data
    ])
    
    # Filter out any rows with all NA values or empty strings
    df = df.dropna(how='all')
    
    # Add sorting options
    col1, col2 = st.columns([3, 1])
    
    with col1:
        sort_col = st.selectbox(
            "Sort by", 
            ["Contest ID", "Name", "Date", "Rank", "Old Rating", "New Rating"],
            index=0
        )
    
    with col2:
        sort_ascending = st.checkbox("Ascending Order", False)
    
    # Apply sorting
    df = df.sort_values(by=sort_col, ascending=sort_ascending)
    
    # Display the table without index column and only populated rows
    st.dataframe(
        df, 
        use_container_width=True, 
        height=300, 
        hide_index=True
    )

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

def render_student_stats(student):
    """Render basic statistics for a student"""
    st.subheader(f"Overview: {student['handle']}")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Problems Attempted", student["stats"]["attempted"])
    
    with col2:
        st.metric("Problems Solved", student["stats"]["solved"])
    
    with col3:
        st.metric("Average Difficulty", student["stats"]["avg_difficulty"])
    
    with col4:
        st.metric("Contests Participated", student["stats"]["num_contests"])

def render_dashboard(students, selected_students, date_range, selected_tags):
    """Render all visualizations for the selected students on a single page"""
    
    if not selected_students:
        st.info("Select a student from the list on the left to view their data")
        return
    
    # Get the selected student data
    selected_student_data = [s for s in students if s["handle"] in selected_students]
    
    if not selected_student_data:
        return
    
    # Display student stats
    for student in selected_student_data:
        render_student_stats(student)
        
        if len(selected_student_data) > 1:
            st.markdown("---")  # Add separator between students in comparison mode
    
    # Rating chart (for all selected students)
    render_rating_chart(students, selected_students)
    
    # Activity heatmap (for first selected student only in comparison mode)
    render_activity_heatmap(students, selected_students, date_range)
    
    # Tag frequency
    render_tag_frequency(students, selected_students, selected_tags)
    
    # Contest table (for first selected student only in comparison mode)
    render_contest_table(students, selected_students)

def load_user_real_names():
    """Load mapping of handles to real names from users.txt file"""
    user_map = {}
    try:
        with open("users.txt", "r") as f:
            # Skip header row and handle possible different formats
            headers = f.readline().strip()
            # For each remaining line, try to extract real name and handle
            for line in f:
                # Remove any whitespace and split by comma
                parts = [part.strip() for part in line.split(',')]
                if len(parts) >= 2:
                    real_name = parts[0]
                    handle = parts[1]
                    user_map[handle] = real_name
    except Exception as e:
        print(f"Error loading user names: {e}")
    return user_map

class PDFWithFooter(BaseDocTemplate):
    """Custom PDF document template with footer on each page"""
    
    def __init__(self, filename, footer_text, date_range=None, **kwargs):
        BaseDocTemplate.__init__(self, filename, **kwargs)
        self.footer_text = footer_text
        self.date_range = date_range
        self.page_width, self.page_height = A4
        
        # Create page template with footer
        frame = Frame(
            self.leftMargin, 
            self.bottomMargin, 
            self.width, 
            self.height - 0.5*inch,  # Reduce height to make room for footer
            id='normal'
        )
        
        template = PageTemplate(
            id='with_footer',
            frames=frame,
            onPage=self.add_footer
        )
        
        self.addPageTemplates([template])
    
    def add_footer(self, canvas, doc):
        """Add footer to each page"""
        canvas.saveState()
        # Set footer text style (small, italic)
        canvas.setFont('Helvetica-Oblique', 8)
        
        # Position at bottom of page
        footer_y = 0.25*inch
        
        # Center align disclaimer
        canvas.drawCentredString(self.page_width/2.0, footer_y, self.footer_text)
        
        # Add date range to bottom right if available
        if self.date_range:
            date_text = f"Period: {self.date_range}"
            # Right align date range text
            canvas.setFont('Helvetica', 8)
            canvas.drawRightString(self.page_width - 0.5*inch, footer_y, date_text)
        
        canvas.restoreState()

def generate_student_pdf(students):
    """Generate a PDF report with one page per student"""
    buffer = io.BytesIO()
    
    # Get current date range from session state
    start_date = st.session_state.date_range["start_date"]
    end_date = st.session_state.date_range["end_date"]
    
    # Format date range for footer
    date_range_text = f"{start_date.strftime('%d/%m/%Y')} - {end_date.strftime('%d/%m/%Y')}"
    
    # Footer text
    footer_text = "This report was automatically generated and is for informational purposes only."
    
    # Use custom document template with footer
    doc = PDFWithFooter(
        buffer, 
        footer_text,
        date_range=date_range_text,
        pagesize=A4,
        rightMargin=0.5*inch,
        leftMargin=0.5*inch,
        topMargin=0.5*inch,
        bottomMargin=0.75*inch  # Increased bottom margin for footer
    )
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=22,
        alignment=TA_CENTER,
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Heading2'],
        fontSize=18,
        alignment=TA_CENTER,
        spaceAfter=12
    )
    
    section_style = ParagraphStyle(
        'Section',
        parent=styles['Heading2'],
        fontSize=14,
        alignment=TA_LEFT,
        spaceAfter=6
    )
    
    normal_style = styles["Normal"]
    
    # Load real names from users.txt
    user_real_names = load_user_real_names()
    
    # List to hold the elements for the PDF
    elements = []
    
    # Process each student
    for student in students:
        handle = student["handle"]
        real_name = user_real_names.get(handle, "Unknown")
        
        # Add real name as title
        elements.append(Paragraph(f"Name: {real_name}", title_style))
        
        # Add handle as subtitle
        elements.append(Paragraph(f"CF: {handle}", subtitle_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # Stats overview
        elements.append(Paragraph("Stats Overview", section_style))
        
        # Create a table for stats
        stats_data = [
            ["Problems Attempted", "Problems Solved", "Average Difficulty", "Contests Participated"],
            [
                str(student["stats"]["attempted"]),
                str(student["stats"]["solved"]),
                str(student["stats"]["avg_difficulty"]),
                str(student["stats"]["num_contests"])
            ]
        ]
        
        stats_table = Table(stats_data, colWidths=[2*inch, 2*inch, 2*inch, 2*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        elements.append(stats_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Daily Activity Calendar
        elements.append(Paragraph("Daily Activity", section_style))
        
        # Generate calendar data for this student only for the selected date range
        calendar_data = generate_calendar_data(student, start_date, end_date)
        
        # Create a dictionary for quick lookup of activity counts by date
        activity_by_date = {}
        for entry in calendar_data:
            if "day" in entry and "month" in entry:
                date_key = f"{entry['day']:02d} {entry['month']:02d}"
                activity_by_date[date_key] = entry["count"]
        
        # Create a table of daily activity for all days in the range with activity
        activity_data = [["Date", "Day of Week", "Problems Solved"]]
        
        # Generate all dates between start and end
        current_date = start_date
        days_with_activity = 0
        
        while current_date <= end_date:
            # Format the date for looking up in activity_by_date
            date_key = current_date.strftime("%d %m")  # Format as "DD MM"
            
            # Get count for this day (0 if no activity)
            count = activity_by_date.get(date_key, 0)
            
            # Only include days with activity
            if count > 0:
                days_with_activity += 1
                # Format for display
                formatted_date = current_date.strftime("%d %b %Y")
                day_of_week = current_date.strftime("%A")
                
                activity_data.append([
                    formatted_date,
                    day_of_week,
                    str(count)
                ])
            
            # Move to next day
            current_date += timedelta(days=1)
        
        # Create table for all days with activity
        if days_with_activity > 0:
            activity_table = Table(activity_data, colWidths=[1.5*inch, 2*inch, 2*inch])
            activity_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            elements.append(activity_table)
        else:
            elements.append(Paragraph("No activity data available for the selected period", normal_style))
        
        elements.append(Spacer(1, 0.3*inch))
        
        # Problem Tags
        elements.append(Paragraph("Problem Tags", section_style))
        
        # Sort tags by frequency
        tags = sorted(
            student["stats"]["freq_tags"].items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:10]  # Top 10 tags
        
        if tags:
            # Create a table for tags
            tag_data = [["Tag", "Count"]]
            for tag, count in tags:
                tag_data.append([tag, str(count)])
            
            tag_table = Table(tag_data, colWidths=[4*inch, 2*inch])
            tag_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            
            elements.append(tag_table)
        else:
            elements.append(Paragraph("No tag data available", normal_style))
        
        elements.append(Spacer(1, 0.3*inch))
        
        # Contest participation table
        elements.append(Paragraph("Contest Participation", section_style))
        
        # Get contest data
        contest_data = student["stats"]["contest_result"]
        
        if contest_data:
            # Sort contests by date (if date_time is available)
            try:
                sorted_contests = sorted(
                    contest_data,
                    key=lambda x: datetime.strptime(x["date_time"], "%b %d %H:%M") if x["date_time"] else datetime.now(),
                    reverse=True  # Most recent first
                )
            except:
                # Fallback if date parsing fails
                sorted_contests = contest_data
                
            # Create a table for contests with date and rating change
            contest_table_data = [["Date", "Contest", "Rank", "Rating", "Change"]]
            
            for contest in sorted_contests[:15]:  # Show top 15 contests
                # Calculate rating change
                rating_change = contest["new_rating"] - contest["old_rating"]
                change_text = f"+{rating_change}" if rating_change > 0 else str(rating_change)
                if contest["old_rating"] == 0 and contest["new_rating"] > 0:
                    change_text = f"+{contest['new_rating']}"  # First contest
                
                contest_table_data.append([
                    contest["date_time"] if contest["date_time"] else "Unknown",
                    # Don't truncate contest names, let them wrap naturally
                    contest["name"],
                    str(contest["rank"]),
                    str(contest["new_rating"]) if contest["new_rating"] > 0 else "Unrated",
                    change_text if contest["new_rating"] > 0 else "Unrated"
                ])
            
            # Create paragraph style for table content with word wrapping
            table_style = ParagraphStyle(
                'TableContent',
                parent=styles['Normal'],
                fontSize=9,
                leading=12  # Space between lines
            )
            
            # Convert contest names to Paragraph objects to enable wrapping
            for i in range(1, len(contest_table_data)):
                contest_table_data[i][1] = Paragraph(contest_table_data[i][1], table_style)
            
            contest_table = Table(contest_table_data, colWidths=[1*inch, 3*inch, 0.7*inch, 0.7*inch, 0.7*inch])
            contest_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (2, 0), (4, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('TOPPADDING', (0, 1), (-1, -1), 6),  # Add padding for wrapped text
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),  # Add padding for wrapped text
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),  # Align text to top of cell when wrapping
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            
            elements.append(contest_table)
        else:
            elements.append(Paragraph("No contest data available", normal_style))
        
        # Add a page break after each student
        if student != students[-1]:
            elements.append(PageBreak())
    
    # Build the PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer

# Main application logic
def main():
    if not st.session_state.students:
        # Show upload screen if no data is loaded
        render_upload_screen()
    else:
        # If data is loaded but no student is selected yet, select the first one
        if not st.session_state.selected_students and st.session_state.students:
            st.session_state.selected_students = [st.session_state.students[0]["handle"]]
        
        # Show dashboard with loaded data
        col1, col2 = st.columns([1, 3])
        
        # Sidebar with student selection and filters
        with col1:
            render_sidebar()
        
        # Main content area
        with col2:
            render_dashboard(
                st.session_state.students, 
                st.session_state.selected_students,
                st.session_state.date_range,
                st.session_state.selected_tags
            )

# Update URL with current filters
def update_url_with_filters(start_date, end_date, selected_students, selected_tags):
    """Update URL query parameters with current filter settings"""
    # Create a new query parameter dict
    params = {}
    
    # Add date range parameters
    params["start_date"] = start_date.strftime("%Y-%m-%d")
    params["end_date"] = end_date.strftime("%Y-%m-%d")
    
    # Don't include student names in the URL - only filters
    # The user doesn't want student handles in the URL
    
    # Add selected tags
    if selected_tags:
        params["tags"] = ",".join(selected_tags)
    
    # Update URL query parameters
    st.query_params.update(params)

if __name__ == "__main__":
    main() 