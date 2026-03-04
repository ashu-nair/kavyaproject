from datetime import datetime, timedelta
from typing import List

from fastapi import HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.orm import Session

from ..models import Seat, SeatStatus


LOCK_EXPIRY_MINUTES = 5


def _is_lock_expired(locked_at: datetime | None) -> bool:
    if not locked_at:
        return False
    return datetime.utcnow() - locked_at > timedelta(minutes=LOCK_EXPIRY_MINUTES)


def get_seats_for_show(db: Session, show_id: int) -> List[Seat]:
    return (
        db.execute(select(Seat).where(Seat.show_id == show_id).order_by(Seat.seat_number))
        .scalars()
        .all()
    )


def lock_seat(db: Session, show_id: int, seat_id: int) -> Seat:
    """
    Lock a seat using pessimistic locking.

    This uses SELECT ... FOR UPDATE inside a DB transaction so that concurrent
    requests for the same seat are serialized by the database.
    """
    with db.begin():
        seat = (
            db.execute(
                select(Seat)
                .where(and_(Seat.id == seat_id, Seat.show_id == show_id))
                .with_for_update()
            )
            .scalars()
            .first()
        )

        if not seat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Seat not found"
            )

        # If seat is locked but the lock is expired, release it before proceeding.
        if seat.status == SeatStatus.LOCKED and _is_lock_expired(seat.locked_at):
            seat.status = SeatStatus.AVAILABLE
            seat.locked_at = None

        if seat.status != SeatStatus.AVAILABLE:
            # Any concurrent request that hits here after a successful lock will fail.
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Seat unavailable"
            )

        seat.status = SeatStatus.LOCKED
        seat.locked_at = datetime.utcnow()
        db.add(seat)

    db.refresh(seat)
    return seat


def cleanup_expired_locks(db: Session) -> int:
    """
    Release seats that have been locked for longer than LOCK_EXPIRY_MINUTES.
    Runs in a background job every minute.
    """
    now = datetime.utcnow()
    threshold = now - timedelta(minutes=LOCK_EXPIRY_MINUTES)

    with db.begin():
        expired_seats = (
            db.execute(
                select(Seat).where(
                    and_(
                        Seat.status == SeatStatus.LOCKED,
                        Seat.locked_at != None,  # noqa: E711
                        Seat.locked_at < threshold,
                    )
                )
            )
            .scalars()
            .all()
        )

        for seat in expired_seats:
            seat.status = SeatStatus.AVAILABLE
            seat.locked_at = None
            db.add(seat)

    return len(expired_seats)

