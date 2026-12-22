def build_work_intervals(
    days,
    saturday_hours=0,
    sunday_hours=0
):

    if type(days) is not int or days <= 0:
        raise ValueError("Invalid number of days")

    if not 0 <= saturday_hours <= 24:
        raise ValueError("Invalid Saturday overtime")

    if not 0 <= sunday_hours <= 24:
        raise ValueError("Invalid Sunday overtime")

    intervals = []

    for day in range(days):

        weekday = day % 7

        if weekday < 5:
            hours = 24

        elif weekday == 5:
            hours = saturday_hours

        else:
            hours = sunday_hours

        if hours == 0:
            continue

        start = day * 1440
        end = start + hours * 60

        if intervals and intervals[-1][1] == start:

            intervals[-1] = (
                intervals[-1][0],
                end
            )

        else:
            intervals.append((start, end))

    return intervals


def find_work_slot(intervals, earliest_start, duration):

    if earliest_start < 0 or duration <= 0:
        raise ValueError("Invalid work parameters")

    for start, end in intervals:

        candidate = max(start, earliest_start)

        if candidate + duration <= end:
            return candidate

    return None

def resource_work_intervals(config, resource):

    days = config["simulation"]["operating_days"]
    minutes_per_day = config["simulation"]["minutes_per_day"]

    calendar = config.get("calendar")

    if calendar is None:
        return [(0, days * minutes_per_day)]

    if minutes_per_day != 1440:
        raise ValueError("Calendar requires 1440 minutes per day")

    overtime = resource.get("overtime", {})

    return build_work_intervals(
        days,
        saturday_hours=overtime.get(
            "saturday_hours",
            calendar.get("saturday_hours", 0)
        ),
        sunday_hours=overtime.get(
            "sunday_hours",
            calendar.get("sunday_hours", 0)
        )
    )

def business_work_intervals(config):

    return resource_work_intervals(
        config,
        {
            "overtime": {
                "saturday_hours": 0,
                "sunday_hours": 0
            }
        }
    )


def scheduled_event_allowed(time, intervals):

    return any(
        start < time <= end
        for start, end in intervals
    )

if __name__ == "__main__":

    regular = build_work_intervals(days=7)

    overtime = build_work_intervals(
        days=7,
        saturday_hours=8,
        sunday_hours=8
    )

    print("Regular calendar:", regular)
    print("Overtime calendar:", overtime)