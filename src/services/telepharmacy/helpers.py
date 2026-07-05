from datetime import datetime, date, time, timedelta
from typing import List, Tuple
from django.utils import timezone
from zoneinfo import ZoneInfo

from .models import (
    Pharmacy, Pharmacist, PharmacistAvailability, PharmacistBreak, PharmacistHoliday,
    PharmacistTimeSlot, PharmacyTiming, PrescriptionOrder, BillingTransaction,
)


def _to_local_date(dt: datetime, tz: ZoneInfo) -> date:
    return dt.astimezone(tz).date()


def _day_bounds(d: date, tz: ZoneInfo) -> Tuple[datetime, datetime]:
    start = datetime.combine(d, time.min, tzinfo=tz)
    end = datetime.combine(d, time.max, tzinfo=tz)
    return start, end


def _intersect(a: Tuple[datetime, datetime], b: Tuple[datetime, datetime]) -> Tuple[datetime, datetime] | None:
    s = max(a[0], b[0])
    e = min(a[1], b[1])
    return (s, e) if s < e else None


def _overlaps(a: Tuple[datetime, datetime], b: Tuple[datetime, datetime]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def _range_from_times(d: date, start_t: time, end_t: time, tz: ZoneInfo) -> Tuple[datetime, datetime]:
    return (
        datetime.combine(d, start_t, tzinfo=tz),
        datetime.combine(d, end_t, tzinfo=tz),
    )


def compute_available_slots(*,
                            pharmacist: Pharmacist,
                            pharmacy: Pharmacy,
                            target_date: date,
                            now_dt: datetime | None = None,
                            ) -> List[datetime]:
    """Return list of available slot *start* datetimes for the local day.

    Rules:
    - Start with intersection(pharmacy open window, pharmacist daily availability window).
    - Remove holidays.
    - Remove breaks.
    - Step by (appointment_duration + buffer_time) minutes; each slot is appointment_duration long.
    - Exclude anything that overlaps existing booked PharmacistTimeSlot(s) or is in the past.
    """
    tz = ZoneInfo(pharmacy.timezone or "UTC")
    now_dt = now_dt or timezone.now().astimezone(tz)

    # 1) Pharmacy open window for that weekday
    try:
        day_idx = target_date.weekday()  # Monday=0
        ph_timing = PharmacyTiming.objects.get(pharmacy=pharmacy, day_of_week=day_idx)
    except PharmacyTiming.DoesNotExist:
        return []
    if ph_timing.is_closed:
        return []
    pharmacy_window = _range_from_times(target_date, ph_timing.open_time, ph_timing.close_time, tz)

    # 2) Pharmacist availability window for that weekday
    try:
        av = PharmacistAvailability.objects.get(pharmacist=pharmacist, day_of_week=day_idx)
    except PharmacistAvailability.DoesNotExist:
        return []
    if not av.is_available:
        return []
    pharm_window = _range_from_times(target_date, av.start_time, av.end_time, tz)

    base_window = _intersect(pharmacy_window, pharm_window)
    if not base_window:
        return []

    # 3) Holidays
    if PharmacistHoliday.objects.filter(
            pharmacist=pharmacist,
            start_date__lte=target_date,
            end_date__gte=target_date,
    ).exists():
        return []

    # 4) Breaks → create list of forbidden windows on that day
    forbidden: List[Tuple[datetime, datetime]] = []
    for br in PharmacistBreak.objects.filter(pharmacist=pharmacist):
        forbidden.append(_range_from_times(target_date, br.start_time, br.end_time, tz))

    # 5) Already booked time slots on that day
    day_start, day_end = _day_bounds(target_date, tz)
    booked = PharmacistTimeSlot.objects.filter(
        pharmacist=pharmacist,
        start_datetime__lt=day_end,
        end_datetime__gt=day_start,
        status="booked",
        is_active=True,
    ).only("start_datetime", "end_datetime")
    forbidden.extend((b.start_datetime.astimezone(tz), b.end_datetime.astimezone(tz)) for b in booked)

    # 6) Walk the base window with step = duration + buffer
    duration = timedelta(minutes=pharmacist.appointment_duration)
    buffer_ = timedelta(minutes=pharmacist.buffer_time)
    step = duration + buffer_

    starts: List[datetime] = []
    cur = base_window[0]
    # Ensure we don't start inside a forbidden range; we simply skip overlap by checking below
    while cur + duration <= base_window[1]:
        slot = (cur, cur + duration)
        # past?
        if slot[0] >= now_dt:
            # conflict?
            if not any(_overlaps(slot, f) for f in forbidden):
                starts.append(slot[0])
        cur = cur + step

    return starts
