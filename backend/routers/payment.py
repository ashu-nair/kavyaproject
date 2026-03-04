import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import UserRole, User
from ..schemas import PaymentRequest, BookingOut
from ..services.booking_service import finalize_booking_after_payment
from ..utils.auth_utils import require_role


router = APIRouter(tags=["payment"])


def current_user_must_be_normal_user(
    user: User = Depends(require_role(UserRole.USER)),
) -> User:
    return user


@router.post("/payment/process", response_model=BookingOut)
def process_payment(
    req: PaymentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(current_user_must_be_normal_user),
):
    """
    Simulate a payment delay and then finalize the booking.

    The concurrency guarantee comes from finalize_booking_after_payment, which
    uses SELECT ... FOR UPDATE to prevent double booking of the same seat.
    """
    time.sleep(3)
    booking = finalize_booking_after_payment(
        db, user_id=current_user.id, show_id=req.show_id, seat_id=req.seat_id
    )
    return booking

