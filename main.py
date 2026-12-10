import sqlite3
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from database import get_connection, init_db
from datetime import date


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Event Registration API", lifespan=lifespan)


class EventCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    date: date
    capacity: int = Field(..., gt=0)


class RegistrationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr


@app.post("/events", status_code=status.HTTP_201_CREATED)
def create_event(event: EventCreate):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO events (name, date, capacity) VALUES (?, ?, ?)",
            (event.name, event.date.isoformat(), event.capacity),
        )
        event_id = cursor.lastrowid
        conn.commit()

        return {
            "id": event_id,
            "name": event.name,
            "date": event.date.isoformat(),
            "capacity": event.capacity,
        }
    finally:
        conn.close()


@app.post("/events/{event_id}/registrations", status_code=status.HTTP_201_CREATED)
def register_for_event(event_id: int, registration: RegistrationCreate):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        conn.execute("BEGIN IMMEDIATE;")

        cursor.execute("SELECT id, capacity FROM events WHERE id = ?", (event_id,))
        event = cursor.fetchone()
        if not event:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tədbir tapılmadı.",
            )

        cursor.execute(
            "SELECT COUNT(*) AS count FROM registrations WHERE event_id = ?",
            (event_id,),
        )
        registered_count = cursor.fetchone()["count"]

        if registered_count >= event["capacity"]:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Tədbirdə boş yer qalmayıb.",
            )

        cursor.execute(
            "INSERT INTO registrations (event_id, name, email) VALUES (?, ?, ?)",
            (event_id, registration.name, registration.email),
        )
        registration_id = cursor.lastrowid
        conn.commit()

        return {
            "id": registration_id,
            "event_id": event_id,
            "name": registration.name,
            "email": registration.email,
        }

    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu e-poçt ünvanı artıq bu tədbirə qeydiyyatdan keçib.",
        )
    finally:
        conn.close()


@app.get("/events/{event_id}")
def get_event_details(event_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT id, name, date, capacity FROM events WHERE id = ?",
            (event_id,),
        )
        event = cursor.fetchone()
        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tədbir tapılmadı.",
            )

        cursor.execute(
            "SELECT COUNT(*) AS count FROM registrations WHERE event_id = ?",
            (event_id,),
        )
        registered_count = cursor.fetchone()["count"]
        remaining_spots = event["capacity"] - registered_count

        return {
            "id": event["id"],
            "name": event["name"],
            "date": event["date"],
            "capacity": event["capacity"],
            "registered_count": registered_count,
            "remaining_spots": remaining_spots,
        }
    finally:
        conn.close()