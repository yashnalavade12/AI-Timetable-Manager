#AI Timetable Manager

AI Timetable Manager is a Streamlit-based application designed to help students plan and manage their study schedules efficiently. The system combines manual task input with constraint-based AI scheduling to automatically generate conflict-free timetables. It also supports adaptive re-planning and basic reminder logic.

This project was developed as Task 2 during a remote internship at Algorithm Aliens.

Features

Manual task editor for adding study tasks with duration, deadline, and priority

Weekly availability and preference intake

AI-based auto-scheduler (constraint-based)

Conflict-free timetable generation

Adaptive re-planning for missed tasks

Basic reminder logic for upcoming sessions

Interactive Streamlit user interface

Export schedule as CSV or JSON

Project Structure
AI_Timetable_Manager/
│
├── app.py                 # Main Streamlit application
├── README.md              # Project documentation
├── requirements.txt       # Python dependencies (optional)
└── demo_video.mp4         # Demo recording (if included)

Scheduling Logic (Overview)

The scheduler works using a constraint-based greedy approach:

User availability is converted into fixed time slots (e.g., 30 minutes)

Tasks are sorted by earliest deadline and highest priority

Each task is assigned the earliest available continuous slot block

Hard constraints are strictly enforced:

No overlapping tasks

Scheduling only within availability

Completion before deadline

Tasks that cannot be scheduled are flagged as conflicts

Adaptive Re-Planning

If a task session is missed:

The task can be manually marked as missed

The scheduler is re-run for remaining tasks

The timetable is updated dynamically without disturbing higher-priority tasks

Reminder Logic

The system includes a minimal reminder mechanism:

Generates reminders before scheduled task start times

Designed for demonstration and logical validation

Can be extended to push notifications in future versions

Installation & Setup
Prerequisites

Python 3.10 or higher

pip package manager

Install Dependencies
pip install streamlit pandas

Run the Application
streamlit run app.py


Then open the browser at:

http://localhost:8501

How to Use

Set weekly availability

Add study tasks with deadlines and priorities

Click Generate Schedule

View the generated timetable

Mark tasks as missed if required

Click Re-plan Schedule to adapt the timetable

Internship Context

Organization: Algorithm Aliens

Role: Machine Learning Intern

Task: AI Timetable Manager (Task 2)

Duration: 3-week sprint

Future Improvements

Advanced preference learning

Task splitting across multiple sessions

Smart workload balancing

Notification system integration

Calendar export support

Author

Yash Nalavade
Machine Learning Intern
Algorithm Aliens
