from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django_tenants.utils import schema_context

from cinemas.models import Movie
from operations.models import Address, CinemaBranch, Hall, Seat, Showtime, ShowtimeSeat
from orders.models import Order, Ticket
from profiles.models import Customer

User = get_user_model()


def notif_url(name: str, **kwargs) -> str:
    """Resolve a notifications URL regardless of whether core/urls.py applies a namespace."""
    for candidate in (name, f"notifications:{name}", f"notifications-v1:{name}"):
        try:
            return reverse(candidate, kwargs=kwargs)
        except NoReverseMatch:
            continue
    raise NoReverseMatch(f"Could not resolve notifications URL: {name}")


@pytest.fixture
def setup_notif_env(make_tenant, db):
    """Provision a tenant with two users and a helper to create orders with tickets."""

    def _setup(schema_name="test_notif", cinema_name="Notif Cinema", host="notif.lvh.me"):
        tenant, domain, client = make_tenant(schema_name, cinema_name, host)

        user1 = User.objects.create_user(
            username=f"{schema_name}_u1",
            email=f"{schema_name}_u1@example.com",
            password="StrongPassword123!",
            phone_number=f'+98915{abs(hash(schema_name + "1")) % 10000000:07d}',
        )
        customer1, _ = Customer.objects.get_or_create(user=user1)

        user2 = User.objects.create_user(
            username=f"{schema_name}_u2",
            email=f"{schema_name}_u2@example.com",
            password="StrongPassword123!",
            phone_number=f'+98916{abs(hash(schema_name + "2")) % 10000000:07d}',
        )

        movie = Movie.objects.create(
            title=f"Notif Movie {schema_name}",
            description="Test movie",
            genre=Movie.GenreChoices.DRAMA,
            duration_minutes=100,
        )

        with schema_context(tenant.schema_name):
            addr = Address.objects.create(province="Tehran", city="Tehran", full_address="Vanak")
            branch = CinemaBranch.objects.create(address=addr, branch_name="Notif Branch")
            hall = Hall.objects.create(branch=branch, name="Hall N", capacity=10)
            seats = [
                Seat.objects.create(hall=hall, row_label="C", seat_number=i) for i in range(1, 5)
            ]
            showtime = Showtime.objects.create(
                hall=hall,
                movie=movie,
                start_time=timezone.now() + timedelta(days=1),
                base_price=100000,
            )
            showtime_seats = [
                ShowtimeSeat.objects.create(showtime=showtime, seat=s, status="SOLD") for s in seats
            ]

        def create_order(order_number: str, seat_indices: list[int], status="PAID"):
            with schema_context(tenant.schema_name):
                order = Order.objects.create(
                    customer=customer1,
                    order_number=order_number,
                    status=status,
                    total_amount=100000 * len(seat_indices),
                    final_amount=100000 * len(seat_indices),
                )
                for idx in seat_indices:
                    Ticket.objects.create(
                        order=order, showtime_seat=showtime_seats[idx], price=100000
                    )
                return order

        return {
            "tenant": tenant,
            "domain": domain,
            "client": client,
            "user1": user1,
            "customer1": customer1,
            "user2": user2,
            "movie": movie,
            "create_order": create_order,
        }

    return _setup
