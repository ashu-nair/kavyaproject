from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import select, and_, join
from sqlalchemy.orm import Session

from ..models import (
    Seat,
    SeatStatus,
    Booking,
    Transaction,
    Movie,
    Theatre,
    Show,
)


def finalize_booking_after_payment(
    db: Session, user_id: int, show_id: int, seat_id: int
) -> Booking:
    """
    Finalize a booking as part of the payment flow.

    This function re-locks the seat row using SELECT ... FOR UPDATE to ensure
    that no concurrent transaction can double-book the same seat.
    """
    with db.begin():
        seat = (
            db.execute(
                select(Seat)
                .where(
                    and_(
                        Seat.id == seat_id,
                        Seat.show_id == show_id,
                    )
                )
                .with_for_update()
            )
            .scalars()
            .first()
        )

        if not seat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Seat not found"
            )

        # If someone already booked this seat in a concurrent tx.
        if seat.status == SeatStatus.BOOKED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Seat already booked",
            )

        if seat.status != SeatStatus.LOCKED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Seat is not locked for payment",
            )

        # Ensure we don't create multiple bookings for the same seat.
        existing_booking = (
            db.execute(select(Booking).where(Booking.seat_id == seat.id))
            .scalars()
            .first()
        )
        if existing_booking:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Booking already exists for this seat",
            )

        booking = Booking(
            user_id=user_id,
            show_id=show_id,
            seat_id=seat.id,
            booking_time=datetime.utcnow(),
        )
        db.add(booking)
        db.flush()  # get booking.id

        txn = Transaction(
            booking_id=booking.id,
            payment_status="SUCCESS",
            created_at=datetime.utcnow(),
        )
        db.add(txn)

        seat.status = SeatStatus.BOOKED
        db.add(seat)

    db.refresh(booking)
    return booking


def get_user_bookings_with_details(db: Session, user_id: int):
    """
    Return bookings joined with movie/theatre/seat details for UI.
    """
    j = (
        join(Booking, Show, Booking.show_id == Show.id)
        .join(Movie, Show.movie_id == Movie.id)
        .join(Theatre, Show.theatre_id == Theatre.id)
        .join(Seat, Booking.seat_id == Seat.id)
    )

    rows = db.execute(
        select(
            Booking,
            Movie.title,
            Theatre.name,
            Seat.seat_number,
        )
        .select_from(j)
        .where(Booking.user_id == user_id)
        .order_by(Booking.booking_time.desc())
    ).all()

    results = []
    for booking, movie_title, theatre_name, seat_number in rows:
        results.append(
            {
                "id": booking.id,
                "user_id": booking.user_id,
                "show_id": booking.show_id,
                "seat_id": booking.seat_id,
                "booking_time": booking.booking_time,
                "movie_title": movie_title,
                "theatre_name": theatre_name,
                "seat_number": seat_number,
            }
        )
    return results


def get_all_bookings_with_details(db: Session):
    """
    Admin report of all bookings.
    """
    j = (
        join(Booking, Show, Booking.show_id == Show.id)
        .join(Movie, Show.movie_id == Movie.id)
        .join(Theatre, Show.theatre_id == Theatre.id)
        .join(Seat, Booking.seat_id == Seat.id)
    )

    rows = db.execute(
        select(
            Booking,
            Movie.title,
            Theatre.name,
            Seat.seat_number,
        )
        .select_from(j)
        .order_by(Booking.booking_time.desc())
    ).all()

    results = []
    for booking, movie_title, theatre_name, seat_number in rows:
        results.append(
            {
                "id": booking.id,
                "user_id": booking.user_id,
                "show_id": booking.show_id,
                "seat_id": booking.seat_id,
                "booking_time": booking.booking_time,
                "movie_title": movie_title,
                "theatre_name": theatre_name,
                "seat_number": seat_number,
            }
        )
    return results

