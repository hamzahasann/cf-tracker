from datetime import datetime
import pandas as pd
from typing import List, Dict, Any

def generate_calendar_data(student: Dict, start_date: datetime, end_date: datetime) -> List[Dict]:
    """Generate calendar data for activity visualization"""
    result = []
    
    for day_key, count in student["stats"]["freq_days"].items():
        try:
            # Parse the day-month format
            day, month = map(int, day_key.split(' '))
            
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
        for contest in student["stats"]["contest_result"]
        if contest["new_rating"] > 0
    ]

def calculate_student_statistics(students: List[Dict]) -> Dict[str, Any]:
    """Calculate various statistics for the students"""
    stats = {
        "total_students": len(students),
        "total_problems_solved": sum(s["stats"]["solved"] for s in students),
        "avg_rating": sum(s["stats"]["avg_difficulty"] for s in students) / len(students) if students else 0,
        "max_problems": max(s["stats"]["solved"] for s in students) if students else 0,
        "min_problems": min(s["stats"]["solved"] for s in students) if students else 0
    }
    
    # Find most frequent tags across all students
    tag_counts = {}
    for student in students:
        for tag, count in student["stats"]["freq_tags"].items():
            if tag in tag_counts:
                tag_counts[tag] += count
            else:
                tag_counts[tag] = count
                
    # Get top 5 tags
    top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    stats["top_tags"] = [{"tag": tag, "count": count} for tag, count in top_tags]
    
    return stats 