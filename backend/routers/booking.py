from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Movie, Show, Theatre, Seat, UserRole, User
from ..schemas import MovieOut, ShowOut, SeatOut, LockSeatRequest, BookingOut
from ..services.seat_service import get_seats_for_show, lock_seat
from ..services.booking_service import get_user_bookings_with_details
from ..utils.auth_utils import require_role


router = APIRouter(
    tags=["booking"],
)


def current_user_must_be_normal_user(
    user: User = Depends(require_role(UserRole.USER)),
) -> User:
    # Wrapper dependency to make intent explicit.
    return user


@router.get("/movies", response_model=list[MovieOut])
def list_movies(
    db: Session = Depends(get_db),
    _: User = Depends(current_user_must_be_normal_user),
):
    return db.query(Movie).all()


@router.get("/shows/{movie_id}")
def list_shows_for_movie(
    movie_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(current_user_must_be_normal_user),
):
    shows = (
        db.query(Show, Theatre)
        .join(Theatre, Show.theatre_id == Theatre.id)
        .filter(Show.movie_id == movie_id)
        .all()
    )
    results = []
    for show, theatre in shows:
        results.append(
            {
                "id": show.id,
                "movie_id": show.movie_id,
                "theatre_id": show.theatre_id,
                "show_time": show.show_time.isoformat(),
                "total_seats": show.total_seats,
                "theatre_name": theatre.name,
                "theatre_location": theatre.location,
            }
        )
    return results


@router.get("/shows/{show_id}/seats", response_model=list[SeatOut])
def list_seats_for_show(
    show_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(current_user_must_be_normal_user),
):
    return get_seats_for_show(db, show_id)


@router.post("/lock-seat", response_model=SeatOut)
def lock_seat_endpoint(
    req: LockSeatRequest,
    db: Session = Depends(get_db),
    _: User = Depends(current_user_must_be_normal_user),
):
    seat = lock_seat(db, req.show_id, req.seat_id)
    return seat


@router.get("/user/bookings")
def user_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(current_user_must_be_normal_user),
):
    return get_user_bookings_with_details(db, current_user.id)

