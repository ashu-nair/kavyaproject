import os
import threading
import time
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine, SessionLocal
from .models import User, UserRole
from .routers import auth, admin, booking, payment
from .services.seat_service import cleanup_expired_locks


def create_app() -> FastAPI:
    app = FastAPI(title="BookMyShow Clone", version="1.0.0")

    # Basic CORS so static HTML files opened from disk can call the API.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(admin.router)
    app.include_router(booking.router)
    app.include_router(payment.router)

    @app.on_event("startup")
    def on_startup() -> None:
        # Create tables if they don't exist.
        Base.metadata.create_all(bind=engine)

        # Ensure there is at least one admin user for demo purposes.
        db = SessionLocal()
        try:
            admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
            if not admin_user:
                default_admin_username = os.getenv("DEFAULT_ADMIN_USERNAME", "admin")
                default_admin_password_hash = os.getenv(
                    "DEFAULT_ADMIN_PASSWORD_HASH"
                )  # Optionally allow pre-hashed password
                from .utils.auth_utils import get_password_hash

                admin_user = User(
                    username=default_admin_username,
                    email="admin@example.com",
                    password_hash=default_admin_password_hash
                    or get_password_hash("admin123"),
                    role=UserRole.ADMIN,
                )
                db.add(admin_user)
                db.commit()
            db.close()
        except Exception:
            db.close()
            raise

        # Start background thread for cleaning expired seat locks.
        def lock_cleanup_worker():
            while True:
                db_session = SessionLocal()
                try:
                    released = cleanup_expired_locks(db_session)
                    if released:
                        print(
                            f"[{datetime.utcnow().isoformat()}] "
                            f"Released {released} expired seat locks"
                        )
                except Exception as exc:  # pragma: no cover - just logging
                    print(f"Error in lock cleanup worker: {exc}")
                finally:
                    db_session.close()
                time.sleep(60)

        threading.Thread(target=lock_cleanup_worker, daemon=True).start()

    return app


app = create_app()

