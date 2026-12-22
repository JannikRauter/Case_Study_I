from datetime import datetime
import pytest
from database import DatabaseConnector
from devices import Device
from reservations import Reservation, ReservationService
from users import User


@pytest.fixture
def temp_db(tmp_path):
    db_file = tmp_path / "test_reservations.json"
    DatabaseConnector.use_database(str(db_file))
    yield
    DatabaseConnector.reset()


def _dt(hour: int) -> datetime:
    return datetime(2027, 1, 11, hour, 0)


def _seed_user_and_device():
    user = User(id="max.mustermann@mci.edu", name="Max Mustermann", role="Reservierer")
    user.store_data()
    DatabaseConnector().get_table("devices").insert(
        {"device_name": "3D-Drucker", "managed_by_user_id": "max.mustermann@mci.edu"}
    )
    return user, "3D-Drucker"


@pytest.mark.parametrize(
    "name,start_h,end_h,expected_conflict",
    [
        ("davor", 8, 9, False),
        ("ragt_hinein", 9, 11, True),
        ("liegt_innen", 10, 11, True),
        ("umschliesst", 9, 13, True),
        ("direkt_danach", 12, 14, False),
    ],
)
def test_check_conflict_five_cases(temp_db, name, start_h, end_h, expected_conflict):
    _seed_user_and_device()
    ReservationService.create_reservation(
        device_id="3D-Drucker",
        user_id="max.mustermann@mci.edu",
        start_date=_dt(10),
        end_date=_dt(12),
    )

    has_conflict = ReservationService.check_conflict(
        device_id="3D-Drucker",
        start_date=_dt(start_h),
        end_date=_dt(end_h),
    )
    assert has_conflict is expected_conflict, f"Failed case: {name}"


def test_create_reservation_rejects_invalid_time_range(temp_db):
    _seed_user_and_device()
    with pytest.raises(ValueError):
        ReservationService.create_reservation(
            device_id="3D-Drucker",
            user_id="max.mustermann@mci.edu",
            start_date=_dt(12),
            end_date=_dt(10),
        )


def test_create_reservation_requires_existing_user_and_device(temp_db):
    _seed_user_and_device()
    with pytest.raises(ValueError):
        ReservationService.create_reservation(
            device_id="3D-Drucker",
            user_id="unknown@mci.edu",
            start_date=_dt(14),
            end_date=_dt(15),
        )
    with pytest.raises(ValueError):
        ReservationService.create_reservation(
            device_id="Unbekanntes-Geraet",
            user_id="max.mustermann@mci.edu",
            start_date=_dt(14),
            end_date=_dt(15),
        )


def test_create_and_delete_reservation(temp_db):
    _seed_user_and_device()
    res = ReservationService.create_reservation(
        device_id="3D-Drucker",
        user_id="max.mustermann@mci.edu",
        start_date=_dt(14),
        end_date=_dt(16),
    )
    assert len(Reservation.find_all()) == 1
    assert isinstance(res.start_date, datetime)
    assert isinstance(res.end_date, datetime)

    assert ReservationService.delete_reservation(res.id) is True
    assert Reservation.find_all() == []


def test_waitlist_fifo_order_and_persistence(temp_db):
    _seed_user_and_device()
    User(id="anna.muster@mci.edu", name="Anna Muster", role="Reservierer").store_data()
    User(id="tim.test@mci.edu", name="Tim Test", role="Reservierer").store_data()

    ReservationService.enqueue_waitlist("3D-Drucker", "max.mustermann@mci.edu")
    ReservationService.enqueue_waitlist("3D-Drucker", "anna.muster@mci.edu")
    ReservationService.enqueue_waitlist("3D-Drucker", "tim.test@mci.edu")

    assert ReservationService.get_waitlist("3D-Drucker") == [
        "max.mustermann@mci.edu",
        "anna.muster@mci.edu",
        "tim.test@mci.edu",
    ]
    assert ReservationService.pop_waitlist("3D-Drucker") == "max.mustermann@mci.edu"
    assert ReservationService.get_waitlist("3D-Drucker") == [
        "anna.muster@mci.edu",
        "tim.test@mci.edu",
    ]
