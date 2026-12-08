from types import SimpleNamespace

import pytest

from app.logic import (
    parse_time,
    minutes_between,
    add_minutes,
    assess_urgency,
    assess_driver_feasibility,
)


def make_case(reference_time, deadline, window_end, available_until="18:00"):
    return SimpleNamespace(
        reference_time=reference_time,
        delivery_deadline=deadline,
        customer_window_end=window_end,
        original_available_until=available_until,
    )


# Time utility tests

def test_parse_valid_time():
    assert parse_time("13:30") is not None


def test_parse_invalid_time():
    assert parse_time("25:90") is None


def test_minutes_between():
    assert minutes_between("13:30", "16:00") == 150


def test_add_minutes():
    assert add_minutes("13:30", 60) == "14:30"


# Urgency tests

def test_case_1_medium_urgency():
    case = make_case("13:30", "17:00", "16:00")
    assert assess_urgency(case)["level"] == "Medium"


def test_case_3_critical_urgency():
    case = make_case("15:00", "16:00", "15:30")
    assert assess_urgency(case)["level"] == "Critical"


def test_low_urgency():
    case = make_case("09:00", "18:00", "17:00")
    assert assess_urgency(case)["level"] == "Low"


def test_missing_reference_time_is_provisional():
    case = make_case("", "17:00", "16:00")
    assert assess_urgency(case)["level"] == "Provisional"


def test_invalid_urgency_time_is_provisional():
    case = make_case("invalid", "17:00", "16:00")
    assert assess_urgency(case)["level"] == "Provisional"


# Driver feasibility tests

def test_original_driver_case_1_feasible():
    result = assess_driver_feasibility(
        "13:30", "14:00", "16:00", "17:00",
        60, "18:00", 8, "Two priority deliveries before 16:00"
    )

    assert result["status"] == "Timing appears feasible"
    assert result["estimated_arrival"] == "14:30"


def test_alternative_driver_case_1_needs_coordination():
    result = assess_driver_feasibility(
        "13:30", "14:00", "16:00", "17:00",
        15, "17:30", 2, "One commitment at 16:30"
    )

    assert result["status"] == "Timing coordination required"
    assert result["estimated_arrival"] == "13:45"


def test_case_3_driver_not_feasible():
    result = assess_driver_feasibility(
        "15:00", "14:30", "15:30", "16:00",
        75, "18:00", 5, "None supplied"
    )

    assert result["status"] == "Not feasible"
    assert result["estimated_arrival"] == "16:15"


def test_invalid_travel_time_is_insufficient():
    result = assess_driver_feasibility(
        "13:30", "14:00", "16:00", "17:00",
        0, "18:00", 5, "None supplied"
    )

    assert result["status"] == "Insufficient information"
    assert result["estimated_arrival"] is None


def test_missing_time_constraint_is_insufficient():
    result = assess_driver_feasibility(
        "13:30", "14:00", "", "17:00",
        60, "18:00", 5, "None supplied"
    )

    assert result["status"] == "Insufficient information"


