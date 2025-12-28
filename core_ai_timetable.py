# short_scheduler_week2.py
from dataclasses import dataclass
from datetime import datetime, date, time, timedelta
from typing import List, Dict, Tuple

SLOT_MINUTES = 30   # slot size in minutes

@dataclass
class Task:
    id: str
    title: str
    duration_minutes: int
    deadline: datetime
    priority: int = 1   # higher = more important

@dataclass
class AvailabilityWindow:
    day_of_week: int        # 0=Mon .. 6=Sun
    start_time: time
    end_time: time

def generate_slots(availability: List[AvailabilityWindow],
                   from_date: date,
                   days: int = 14) -> Dict[date, List[Tuple[datetime, datetime]]]:
    """Convert weekly availability to 30-minute slots for the next N days."""
    calendar: Dict[date, List[Tuple[datetime, datetime]]] = {}
    delta = timedelta(minutes=SLOT_MINUTES)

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
                   calendar: Dict[date, List[Tuple[datetime, datetime]]]):
    """
    Simple greedy scheduler:
    - sort tasks by (deadline, priority desc)
    - assign earliest free continuous block that fits before deadline
    """
    # occupied flags parallel to calendar structure
    occupied = {d: [False] * len(slots) for d, slots in calendar.items()}

    tasks_sorted = sorted(tasks, key=lambda t: (t.deadline, -t.priority))
    schedule = {}
    conflicts = []

    for t in tasks_sorted:
        needed_slots = (t.duration_minutes + SLOT_MINUTES - 1) // SLOT_MINUTES
        assigned = False

        for day in sorted(calendar.keys()):
            # skip days after deadline
            if datetime.combine(day, time.min) > t.deadline:
                break

            slots = calendar[day]
            if len(slots) < needed_slots:
                continue

            for i in range(len(slots) - needed_slots + 1):
                if any(occupied[day][j] for j in range(i, i + needed_slots)):
                    continue
                # found a continuous free block
                for j in range(i, i + needed_slots):
                    occupied[day][j] = True
                start = slots[i][0]
                end = slots[i + needed_slots - 1][1]
                schedule[t.id] = (start, end)
                assigned = True
                break
            if assigned:
                break

        if not assigned:
            conflicts.append(t)

    return schedule, conflicts

# ------------------ demo ------------------ #
if __name__ == "__main__":
    # Mon-Fri 17:00-22:00
    availability = [
        AvailabilityWindow(day_of_week=i, start_time=time(17, 0), end_time=time(22, 0))
        for i in range(5)
    ]

    from_date = date(2025, 11, 17)
    cal = generate_slots(availability, from_date, days=14)

    tasks = [
        Task("t1", "Algorithms", 90, datetime(2025,11,20,23,59), priority=3),
        Task("t2", "ML Assignment", 60, datetime(2025,11,18,23,59), priority=4),
        Task("t3", "OS Notes", 120, datetime(2025,11,25,23,59), priority=2),
        Task("t4", "DS Revision", 45, datetime(2025,11,19,23,59), priority=5),
    ]

    schedule, conflicts = schedule_tasks(tasks, cal)

    print("=== Schedule ===")
    for tid, (s, e) in schedule.items():
        print(tid, s, "->", e)

    print("\n=== Conflicts ===")
    if not conflicts:
        print("None")
    else:
        for c in conflicts:
            print(c.id, c.title, "deadline:", c.deadline)
