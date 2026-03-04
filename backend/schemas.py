from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, EmailStr

from .models import UserRole, SeatStatus


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: UserRole

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MovieCreate(BaseModel):
    title: str
    duration: int
    language: str
    genre: str


class MovieOut(BaseModel):
    id: int
    title: str
    duration: int
    language: str
    genre: str

    class Config:
        from_attributes = True


class ShowCreate(BaseModel):
    movie_id: int
    theatre_id: int
    show_time: datetime
    total_seats: int


class ShowOut(BaseModel):
    id: int
    movie_id: int
    theatre_id: int
    show_time: datetime
    total_seats: int

    class Config:
        from_attributes = True


class TheatreCreate(BaseModel):
    name: str
    location: str


class TheatreOut(BaseModel):
    id: int
    name: str
    location: str

    class Config:
        from_attributes = True


class SeatOut(BaseModel):
    id: int
    show_id: int
    seat_number: str
    status: SeatStatus
    locked_at: Optional[datetime]

    class Config:
        from_attributes = True


class AddSeatsRequest(BaseModel):
    show_id: int
    seat_numbers: List[str]


class LockSeatRequest(BaseModel):
    show_id: int
    seat_id: int


class PaymentRequest(BaseModel):
    booking_id: Optional[int] = None
    show_id: int
    seat_id: int


class BookingOut(BaseModel):
    id: int
    user_id: int
    show_id: int
    seat_id: int
    booking_time: datetime

    class Config:
        from_attributes = True


class BookingWithDetails(BookingOut):
    movie_title: str
    theatre_name: str
    seat_number: str

