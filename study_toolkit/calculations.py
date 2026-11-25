def calculate_total(durations):
    return sum(durations)

def convert_to_hours(durations):
    return [
        round(duration / 60, 2)
        for duration in durations
    ]
