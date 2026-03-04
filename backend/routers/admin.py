from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Movie, Theatre, Show, Seat
from ..schemas import (
    MovieCreate,
    MovieOut,
    ShowCreate,
    ShowOut,
    TheatreCreate,
    TheatreOut,
    AddSeatsRequest,
)
from ..services.booking_service import get_all_bookings_with_details
from ..utils.auth_utils import require_role
from ..models import UserRole


router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_role(UserRole.ADMIN))],
)


@router.post("/add-movie", response_model=MovieOut)
def add_movie(movie_in: MovieCreate, db: Session = Depends(get_db)):
    movie = Movie(**movie_in.dict())
    db.add(movie)
    db.commit()
    db.refresh(movie)
    return movie


@router.post("/add-theatre", response_model=TheatreOut)
def add_theatre(theatre_in: TheatreCreate, db: Session = Depends(get_db)):
    theatre = Theatre(**theatre_in.dict())
    db.add(theatre)
    db.commit()
    db.refresh(theatre)
    return theatre


@router.post("/create-show", response_model=ShowOut)
def create_show(show_in: ShowCreate, db: Session = Depends(get_db)):
    # Basic validation
    movie = db.query(Movie).filter(Movie.id == show_in.movie_id).first()
    theatre = db.query(Theatre).filter(Theatre.id == show_in.theatre_id).first()
    if not movie or not theatre:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid movie or theatre id",
        )

    show = Show(**show_in.dict())
    db.add(show)
    db.commit()
    db.refresh(show)
    return show


@router.post("/add-seats")
def add_seats(req: AddSeatsRequest, db: Session = Depends(get_db)):
    show = db.query(Show).filter(Show.id == req.show_id).first()
    if not show:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Show not found"
        )

    created = 0
    for seat_number in req.seat_numbers:
        exists = (
            db.query(Seat)
            .filter(Seat.show_id == req.show_id, Seat.seat_number == seat_number)
            .first()
        )
        if exists:
            continue
        seat = Seat(show_id=req.show_id, seat_number=seat_number)
        db.add(seat)
        created += 1

    db.commit()
    return {"created": created}


@router.get("/bookings")
def admin_bookings(db: Session = Depends(get_db)):
    return get_all_bookings_with_details(db)


@router.delete("/cancel-show/{show_id}")
def cancel_show(show_id: int, db: Session = Depends(get_db)):
    show = db.query(Show).filter(Show.id == show_id).first()
    if not show:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Show not found"
        )

    # Delete seats, bookings and the show itself
    seats = db.query(Seat).filter(Seat.show_id == show_id).all()
    for seat in seats:
        db.delete(seat)

    db.delete(show)
    db.commit()
    return {"detail": "Show cancelled"}

