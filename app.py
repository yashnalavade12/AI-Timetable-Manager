# app.py
import streamlit as st
import pandas as pd
from dataclasses import dataclass
from datetime import datetime, date, time, timedelta
from typing import List, Dict, Tuple

# -------------------------
# Minimal data models + scheduler (short version)
# -------------------------
@dataclass
class Task:
    id: str
    title: str
    duration_minutes: int
    deadline: datetime
    priority: int = 1

@dataclass
class AvailabilityWindow:
    day_of_week: int  # 0=Mon .. 6=Sun
    start_time: time
    end_time: time

def generate_slots(availability: List[AvailabilityWindow],
                   from_date: date,
                   days: int = 14,
                   slot_minutes: int = 30) -> Dict[date, List[Tuple[datetime, datetime]]]:
    calendar: Dict[date, List[Tuple[datetime, datetime]]] = {}
    delta = timedelta(minutes=slot_minutes)
    for d in range(days):
        day = from_date + timedelta(days=d)
        calendar[day] = []
        dow = day.weekday()
        for aw in availability:
            if aw.day_of_week != dow:
                continue
            start_dt = datetime.combine(day, aw.start_time)
            end_dt = datetime.combine(day, aw.end_time)
            cur = start_dt
            while cur + delta <= end_dt:
                calendar[day].append((cur, cur + delta))
                cur += delta
    return calendar

def schedule_tasks(tasks: List[Task],
                   calendar: Dict[date, List[Tuple[datetime, datetime]]],
                   slot_minutes: int = 30):
    occupied = {d: [False] * len(slots) for d, slots in calendar.items()}
    tasks_sorted = sorted(tasks, key=lambda t: (t.deadline, -t.priority))
    schedule = {}
    conflicts = []

    for t in tasks_sorted:
        needed_slots = (t.duration_minutes + slot_minutes - 1) // slot_minutes
        assigned = False

        for day in sorted(calendar.keys()):
            # skip days strictly after deadline
            if datetime.combine(day, time.min) > t.deadline:
                break

            slots = calendar[day]
            if len(slots) < needed_slots:
                continue

            for i in range(len(slots) - needed_slots + 1):
                if any(occupied[day][j] for j in range(i, i + needed_slots)):
                    continue
                # assign block
                for j in range(i, i + needed_slots):
                    occupied[day][j] = True
                start = slots[i][0]
                end = slots[i + needed_slots - 1][1]
                schedule[t.id] = (start, end, t.title, t.duration_minutes, t.priority)
                assigned = True
                break
            if assigned:
                break

        if not assigned:
            conflicts.append(t)

    return schedule, conflicts
def adaptive_replan(all_tasks, current_schedule, missed_task_id, calendar, slot_minutes: int = 30):
    """
    Adaptive re-planning logic (Week 3):
    - Remove missed task
    - Re-run scheduler for remaining tasks
    """

    # Remove missed task from task list
    remaining_tasks = [t for t in all_tasks if t.id != missed_task_id]

    # Re-run scheduler on remaining tasks
    new_schedule, conflicts = schedule_tasks(remaining_tasks, calendar, slot_minutes)

    return new_schedule, conflicts


# -------------------------
# Streamlit UI
# -------------------------
st.set_page_config(page_title="AI Timetable - Scheduler", layout="wide")
st.title("AI Timetable Manager — Scheduler (Streamlit)")

st.markdown("""
A compact scheduler that:
- Converts weekly availability into 30-min slots,
- Schedules tasks (duration, deadline, priority) greedily (earliest-deadline, highest-priority),
- Returns scheduled tasks and conflicts.
""")

# Sidebar: planning horizon and default slot size info
with st.sidebar:
    st.header("Planner Settings")
    start_date = st.date_input("Plan start date", value=date.today())
    planning_days = st.number_input("Planning horizon (days)", min_value=1, max_value=60, value=14)
    slot_minutes = st.selectbox("Slot size (min)", [15, 30, 60], index=1)
    st.caption("Short scheduler: contiguous blocks only. Soft prefs coming in later weeks.")
# set slot size for scheduler functions
slot_size_minutes = int(slot_minutes)

# Availability input (per-day)
st.subheader("Weekly Availability (set time windows for each weekday)")
st.info("Tick a day to enable availability; set start and end times. Times are local machine times.")

weekday_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
availability_inputs = []
cols = st.columns(7)
for i, col in enumerate(cols):
    with col:
        enabled = st.checkbox(weekday_names[i], value=(i < 5), key=f"day_{i}_enabled")
        if enabled:
            start_t = st.time_input(f"{weekday_names[i]} start", value=time(17,0), key=f"start_{i}")
            end_t = st.time_input(f"{weekday_names[i]} end", value=time(22,0), key=f"end_{i}")
            # ensure start < end
            if datetime.combine(date.today(), start_t) >= datetime.combine(date.today(), end_t):
                st.warning("Start must be before end", icon="⚠️")
            else:
                availability_inputs.append(AvailabilityWindow(day_of_week=i, start_time=start_t, end_time=end_t))

# Task input: small form to add tasks
st.subheader("Add Task (or upload CSV)")
with st.form("task_form", clear_on_submit=True):
    t_id = st.text_input("Task ID (unique)", value="")
    t_title = st.text_input("Title", value="")
    t_duration = st.number_input("Duration (minutes)", min_value=1, value=60)
    t_deadline_date = st.date_input("Deadline date", value=start_date)
    t_deadline_time = st.time_input("Deadline time", value=time(23,59))
    t_priority = st.slider("Priority (higher = schedule earlier)", 1, 5, 3)
    submitted = st.form_submit_button("Add task")
    if submitted:
        if not t_id:
            st.error("Provide a unique Task ID.")
        else:
            if "tasks_list" not in st.session_state:
                st.session_state["tasks_list"] = []
            st.session_state["tasks_list"].append({
                "id": t_id,
                "title": t_title,
                "duration_minutes": int(t_duration),
                "deadline": datetime.combine(t_deadline_date, t_deadline_time),
                "priority": int(t_priority)
            })
            st.success(f"Added task {t_id}")

# CSV upload support
uploaded = st.file_uploader("Or upload tasks CSV (columns: id,title,duration_minutes,deadline_iso,priority)", type=["csv"])
if uploaded:
    try:
        df_in = pd.read_csv(uploaded)
        # expect deadline_iso column formatted like 2025-11-18T23:59:00
        parsed = []
        for _, r in df_in.iterrows():
            parsed.append({
                "id": str(r["id"]),
                "title": str(r.get("title","")),
                "duration_minutes": int(r["duration_minutes"]),
                "deadline": pd.to_datetime(r["deadline_iso"]).to_pydatetime(),
                "priority": int(r.get("priority",1))
            })
        st.session_state["tasks_list"] = parsed
        st.success(f"Loaded {len(parsed)} tasks from CSV")
    except Exception as e:
        st.error(f"CSV parse error: {e}")

# Show current tasks
st.subheader("Tasks")
if "tasks_list" not in st.session_state:
    st.session_state["tasks_list"] = []

tasks_df = pd.DataFrame(st.session_state["tasks_list"])
if not tasks_df.empty:
    # show user-friendly date formatting
    if "deadline" in tasks_df.columns:
        tasks_df["deadline"] = tasks_df["deadline"].apply(lambda dt: dt.strftime("%Y-%m-%d %H:%M"))
    st.dataframe(tasks_df)
else:
    st.info("No tasks added yet. Add tasks via the form or upload a CSV.")

# Run scheduler button
st.subheader("Run Scheduler")
if st.button("Generate Schedule"):
    if not availability_inputs:
        st.error("No availability defined. Enable at least one weekday in the availability boxes.")
    elif not st.session_state["tasks_list"]:
        st.error("No tasks to schedule. Add tasks first.")
    else:
        # generate slots
        # convert availability windows to our generator's format
        # NOTE: use the simple generator defined earlier
        from_date = start_date
        # Build availability list for generator
        avail_list = availability_inputs
        calendar = generate_slots(avail_list, from_date, days=int(planning_days), slot_minutes=slot_size_minutes)
        # Convert session state's tasks to Task dataclass list
        task_objs = []
        for t in st.session_state["tasks_list"]:
            # if deadline already a datetime keep, else ensure conversion
            dl = t["deadline"]
            if isinstance(dl, str):
                dl = datetime.fromisoformat(dl)
            task_objs.append(Task(id=t["id"], title=t["title"], duration_minutes=int(t["duration_minutes"]),
                                  deadline=dl, priority=int(t.get("priority",1))))
        schedule, conflicts = schedule_tasks(task_objs, calendar, slot_minutes=slot_size_minutes)
            # store results for adaptive re-planning
        st.session_state["schedule"] = schedule
        st.session_state["conflicts"] = conflicts
        st.session_state["calendar"] = calendar
        st.session_state["task_objs"] = task_objs


        # Build results dataframe
        rows = []
        for tid, v in schedule.items():
            start_dt, end_dt, title, duration, prio = v
            rows.append({
                "task_id": tid,
                "title": title,
                "start": start_dt,
                "end": end_dt,
                "duration_min": duration,
                "priority": prio,
                "date": start_dt.date()
            })
        sched_df = pd.DataFrame(rows).sort_values(["date","start"])

        st.success("Schedule generated")
        st.subheader("Scheduled Tasks")
        if not sched_df.empty:
            st.dataframe(sched_df.astype({"start":"string","end":"string"}))
            # download buttons
            st.download_button("Download schedule CSV", sched_df.to_csv(index=False).encode("utf-8"), "schedule.csv", "text/csv")
            st.download_button("Download schedule JSON", sched_df.to_json(orient="records", date_format="iso").encode("utf-8"), "schedule.json")
        else:
            st.info("No tasks were scheduled.")

        st.subheader("Conflicts (unscheduled tasks)")
        if not conflicts:
            st.write("None — all tasks scheduled")
        else:
            conflicts_df = pd.DataFrame([{"id": t.id, "title": t.title, "duration_min": t.duration_minutes, "deadline": t.deadline} for t in conflicts])
            st.dataframe(conflicts_df)

        # -------------------------
# Adaptive Re-Planning UI
# -------------------------
st.subheader("Adaptive Re-Planning")

if "schedule" in st.session_state and st.session_state["schedule"]:
    missed_task_id = st.selectbox(
        "Mark a task as missed",
        options=list(st.session_state["schedule"].keys())
    )

    if st.button("Re-plan Schedule"):
        new_schedule, new_conflicts = adaptive_replan(
            st.session_state["task_objs"],
            st.session_state["schedule"],
            missed_task_id,
            st.session_state["calendar"],
            slot_minutes=st.session_state.get("slot_size_minutes", 30)
        )

        # update stored results
        st.session_state["schedule"] = new_schedule
        st.session_state["conflicts"] = new_conflicts

        st.success("Schedule updated using adaptive re-planning.")
else:
    st.info("Generate a schedule first to enable adaptive re-planning.")
