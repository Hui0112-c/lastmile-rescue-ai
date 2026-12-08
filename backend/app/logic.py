
from datetime import datetime, timedelta


def parse_time(value):
    """Parse a 24-hour HH:MM time."""
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%H:%M")
    except (ValueError, AttributeError):
        return None


def minutes_between(now, later):
    """Return minutes between two HH:MM values."""
    a = parse_time(now)
    b = parse_time(later)
    if not a or not b:
        return None
    return int((b - a).total_seconds() // 60)


def add_minutes(time_value, minutes):
    """Calculate an estimated arrival time."""
    parsed = parse_time(time_value)
    if not parsed or minutes is None:
        return None
    return (parsed + timedelta(minutes=minutes)).strftime("%H:%M")


def is_missing(value):
    if value is None:
        return True
    return str(value).strip().lower() in (
        "", "unknown", "not provided", "not supplied", "n/a"
    )


def assess_urgency(case):
    if not case.reference_time:
        return {
            "level": "Provisional",
            "reason": "Simulation reference time is missing; urgency cannot be calculated reliably."
        }

    deadline_mins = minutes_between(
        case.reference_time, case.delivery_deadline
    )
    customer_mins = minutes_between(
        case.reference_time, case.customer_window_end
    )

    if deadline_mins is None or customer_mins is None:
        return {
            "level": "Provisional",
            "reason": "One or more time values are invalid. Expected HH:MM format."
        }

    tightest = min(deadline_mins, customer_mins)

    if tightest < 0:
        level = "Critical"
    elif tightest <= 30:
        level = "Critical"
    elif tightest <= 90:
        level = "High"
    elif tightest <= 180:
        level = "Medium"
    else:
        level = "Low"

    driver_mins = minutes_between(
        case.reference_time, case.original_available_until
    )

    return {
        "level": level,
        "reason": (
            f"The tighter time constraint is {tightest} minutes away. "
            f"Deadline remaining: {deadline_mins} minutes; "
            f"customer window remaining: {customer_mins} minutes."
        ),
        "tightest_constraint_minutes": tightest,
        "deadline_minutes": deadline_mins,
        "customer_window_minutes": customer_mins,
        "original_driver_available_minutes": driver_mins
    }


def assess_driver_feasibility(
    reference_time,
    window_start,
    window_end,
    deadline,
    travel_minutes,
    available_until,
    remaining_stops,
    other_deadlines
):
    """Evaluate a driver's estimated arrival against supplied time constraints."""

    if travel_minutes is None or travel_minutes <= 0:
        return {
            "status": "Insufficient information",
            "estimated_arrival": None,
            "reason": "A valid positive travel-time estimate is required."
        }

    arrival = add_minutes(reference_time, travel_minutes)

    if not arrival:
        return {
            "status": "Insufficient information",
            "estimated_arrival": None,
            "reason": "A valid simulation reference time is required."
        }

    arrival_from_start = minutes_between(reference_time, window_start)
    arrival_from_end = minutes_between(reference_time, window_end)
    arrival_from_deadline = minutes_between(reference_time, deadline)
    available_minutes = minutes_between(reference_time, available_until)

    if None in (
        arrival_from_start,
        arrival_from_end,
        arrival_from_deadline,
        available_minutes
    ):
        return {
            "status": "Insufficient information",
            "estimated_arrival": arrival,
            "reason": "One or more time constraints are missing or invalid."
        }

    if travel_minutes > arrival_from_deadline:
        return {
            "status": "Not feasible",
            "estimated_arrival": arrival,
            "reason": (
                f"Estimated arrival at {arrival} is after the "
                f"delivery deadline of {deadline}."
            )
        }

    if travel_minutes > available_minutes:
        return {
            "status": "Not feasible",
            "estimated_arrival": arrival,
            "reason": (
                f"The estimated arrival at {arrival} is after "
                f"the driver's stated availability ending at {available_until}."
            )
        }

    if travel_minutes < arrival_from_start:
        return {
            "status": "Timing coordination required",
            "estimated_arrival": arrival,
            "reason": (
                f"Estimated arrival at {arrival} is before the "
                f"customer window starts at {window_start}. "
                "Customer coordination is required."
            )
        }

    if travel_minutes > arrival_from_end:
        return {
            "status": "Not feasible",
            "estimated_arrival": arrival,
            "reason": (
                f"Estimated arrival at {arrival} is after "
                f"the customer window ends at {window_end}."
            )
        }

    if is_missing(other_deadlines):
        commitment_note = (
            " Other delivery commitments have not been supplied "
            "and must be verified."
        )
    else:
        commitment_note = (
            f" Supplied commitments require verification: {other_deadlines}."
        )

    if remaining_stops is None:
        stop_note = " Remaining stops are unknown."
    else:
        stop_note = f" The driver has {remaining_stops} remaining stops."

    return {
        "status": "Timing appears feasible",
        "estimated_arrival": arrival,
        "reason": (
            f"Estimated arrival at {arrival} is within the customer "
            f"window and before the delivery deadline."
            f"{stop_note}{commitment_note}"
        )
    }


def build_case_context(case):
    return {
        "parcel_id": case.parcel_id,
        "original_driver": {
            "id": case.original_driver_code,
            "location": case.original_driver_location,
            "remaining_stops": case.original_remaining_stops,
            "parcels_remaining": case.original_parcels_remaining,
            "travel_minutes": case.original_travel_minutes,
            "available_until": case.original_available_until,
            "other_deadlines": case.original_other_deadlines
        },
        "alternative_driver": {
            "id": case.alternative_driver_code,
            "location": case.alternative_driver_location,
            "remaining_stops": case.alternative_remaining_stops,
            "parcels_remaining": case.alternative_parcels_remaining,
            "travel_minutes": case.alternative_travel_minutes,
            "available_until": case.alternative_available_until,
            "other_deadlines": case.alternative_other_deadlines
        } if case.alternative_driver_code else None,
        "delivery": {
            "location": case.delivery_location,
            "failed_reason": case.failed_reason,
            "failure_time": case.failure_time,
            "customer_window": (
                f"{case.customer_window_start}-{case.customer_window_end}"
            ),
            "deadline": case.delivery_deadline,
            "reference_time": case.reference_time or None
        }
    }


def deterministic_analysis(case):
    urgency = assess_urgency(case)

    original = assess_driver_feasibility(
        case.reference_time,
        case.customer_window_start,
        case.customer_window_end,
        case.delivery_deadline,
        case.original_travel_minutes,
        case.original_available_until,
        case.original_remaining_stops,
        case.original_other_deadlines
    )

    alternative = None

    if case.alternative_driver_code:
        alternative = assess_driver_feasibility(
            case.reference_time,
            case.customer_window_start,
            case.customer_window_end,
            case.delivery_deadline,
            case.alternative_travel_minutes,
            case.alternative_available_until,
            case.alternative_remaining_stops,
            case.alternative_other_deadlines
        )

    missing = []

    required_fields = [
        ("Simulation reference time", case.reference_time),
        ("Customer window start", case.customer_window_start),
        ("Customer window end", case.customer_window_end),
        ("Delivery deadline", case.delivery_deadline),
        ("Original driver availability", case.original_available_until),
        ("Original driver travel-time estimate", case.original_travel_minutes)
    ]

    for label, value in required_fields:
        if is_missing(value):
            missing.append(label)

    if case.alternative_driver_code:
        for label, value in [
            ("Alternative driver location", case.alternative_driver_location),
            ("Alternative driver availability", case.alternative_available_until),
            ("Alternative driver travel-time estimate", case.alternative_travel_minutes)
        ]:
            if is_missing(value):
                missing.append(label)

    return {
        "problem_summary": (
            f"Parcel {case.parcel_id} had an unsuccessful delivery attempt "
            f"because: {case.failed_reason}. "
            f"Delivery location: {case.delivery_location}."
        ),
        "urgency": urgency,
        "original_driver_feasibility": original["reason"],
        "original_driver_assessment": original,
        "alternative_driver_assessment": alternative,
        "missing_information": missing,
        "data_notice": (
            "All route, location, workload and travel information is "
            "manually supplied demonstration data. No live GPS or "
            "courier-system data is connected. Arrival times are estimates, "
            "not confirmed arrival times."
        )
    }
