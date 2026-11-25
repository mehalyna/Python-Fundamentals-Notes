def calculate_total(durations):
    return sum(durations)

def filter_sessions(durations, minimum_duration):
    return [
        duration
        for duration in durations
        if duration >= minimum_duration
    ]

def convert_to_hours(durations):
    return [round(duration / 60, 2) for duration in durations]

