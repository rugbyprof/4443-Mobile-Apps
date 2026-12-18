"""
gym_app.py - Gym Class Bookings (Module 18 exercise)
====================================================
Today's classes as cards. Type your name, then Book, Join waitlist or
Cancel. The rules all live in the gym package (gym/service.py); this
file only shows them.

    flet run gym_app.py

Members have sent in three bug reports about THIS file (README, Part B).
Reproduce each one with a screen test in tests/test_gym_app.py first,
watch it fail, then fix the bug here.

Each card has key="class-<id>" (class-yoga, class-hiit...), so a test
can find one card and look or tap inside it:

    card = app.find(key="class-yoga")
    await app.tap(text="Book", within=card)
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Callable

import flet as ft

from gym.errors import AlreadyBooked, GymError, TooManyBookings
from gym.models import GymClass, when
from gym.repository import MemoryRepository
from gym.sample import seed
from gym.service import GymService

log = logging.getLogger(__name__)


def build_service(clock: Callable[[], datetime] = datetime.now) -> GymService:
    """A service with today's sample classes (tests pass in a fake clock)."""
    service = GymService(MemoryRepository(), clock=clock)
    seed(service, clock())
    return service


def availability(service: GymService, gym_class: GymClass) -> str:
    left = service.spots_left(gym_class.id)
    if left:
        return f"{left} of {gym_class.capacity} spots left"
    return f"Full · {len(service.waitlist(gym_class.id))} waiting"


def class_card(service: GymService, gym_class: GymClass, member: str,
               on_book: Callable[[GymClass], None], on_cancel: Callable[[GymClass], None]) -> ft.Card:
    place = service.position(gym_class.id, member) if member.strip() else None
    if place == 0:
        status = ft.Text("You're booked", color=ft.Colors.PRIMARY, weight=ft.FontWeight.BOLD)
        action = ft.OutlinedButton("Cancel", on_click=lambda e: on_cancel(gym_class))
    elif place:
        status = ft.Text(f"Waitlist #{place}", color=ft.Colors.TERTIARY, weight=ft.FontWeight.BOLD)
        action = ft.OutlinedButton("Cancel", on_click=lambda e: on_cancel(gym_class))
    else:
        status = ft.Text("")
        label = "Book" if service.spots_left(gym_class.id) else "Join waitlist"
        action = ft.FilledButton(label, on_click=lambda e: on_book(gym_class))

    return ft.Card(
        key=f"class-{gym_class.id}",
        content=ft.Container(
            padding=16,
            content=ft.Column(spacing=6, controls=[
                ft.Row([ft.Text(gym_class.name, size=18, weight=ft.FontWeight.BOLD), status],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Text(f"{when(gym_class.starts)} · {gym_class.minutes} min · {gym_class.coach}",
                        color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Row([ft.Text(availability(service, gym_class)), action],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ]),
        ),
    )


@ft.component
def GymApp(service: GymService):
    member, set_member = ft.use_state("Ana")
    version, set_version = ft.use_state(0)        # bump it to redraw after the service changes

    def refresh():
        set_version(lambda v: v + 1)

    def say(message: str):
        ft.context.page.show_dialog(ft.SnackBar(ft.Text(message)))

    def book(gym_class: GymClass):
        try:
            service.book(gym_class.id, member)
        except (AlreadyBooked, TooManyBookings) as e:
            say(e.message)
            return
        refresh()
        say(f"Booked {gym_class.name}")

    def cancel(gym_class: GymClass):
        try:
            promoted = service.cancel(gym_class.id, member)
        except GymError as e:
            say(e.message)
            return
        if promoted:
            log.info("%s got the place", promoted.member)
        say(f"Cancelled {gym_class.name}")

    booked = service.upcoming(member) if member.strip() else []
    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=12,
            controls=[
                ft.Text("Classes", size=26, weight=ft.FontWeight.BOLD),
                ft.TextField(label="Your name", value=member, on_change=lambda e: set_member(e.control.value)),
                ft.Text(f"{len(booked)} of 3 classes booked" if member.strip() else "Type your name to book"),
                *[class_card(service, c, member, book, cancel) for c in service.classes()],
            ],
        ),
    )


def main(page: ft.Page):
    page.title = "Gym classes"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 16
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(GymApp, build_service())


if __name__ == "__main__":
    ft.run(main)
