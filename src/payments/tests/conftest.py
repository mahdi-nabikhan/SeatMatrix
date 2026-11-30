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


def payment_url(name: str, **kwargs) -> str:
    """Resolve a payments URL regardless of whether core/urls.py applies a namespace."""
    for candidate in (name, f"payments:{name}", f"payments-v1:{name}"):
        try:
            return reverse(candidate, kwargs=kwargs)
        except NoReverseMatch:
            continue
    raise NoReverseMatch(f"Could not resolve payments URL: {name}")


@pytest.fixture
def setup_payment_env(make_tenant, db):
    """Provision a tenant with a customer, a non-customer user, and a helper to build PENDING orders."""

    def _setup(schema_name="test_pay", cinema_name="Payment Cinema", host="pay.lvh.me"):
        tenant, domain, client = make_tenant(schema_name, cinema_name, host)

        user = User.objects.create_user(
            username=f"{schema_name}_cust",
            email=f"{schema_name}_cust@example.com",
            password="StrongPassword123!",
            phone_number=f'+98912{abs(hash(schema_name + "1")) % 10000000:07d}',
        )
        customer, _ = Customer.objects.get_or_create(user=user)

        other_user = User.objects.create_user(
            username=f"{schema_name}_other",
            email=f"{schema_name}_other@example.com",
            password="StrongPassword123!",
            phone_number=f'+98913{abs(hash(schema_name + "2")) % 10000000:07d}',
        )
        other_customer, _ = Customer.objects.get_or_create(user=other_user)

        non_customer = User.objects.create_user(
            username=f"{schema_name}_nc",
            email=f"{schema_name}_nc@example.com",
            password="StrongPassword123!",
            phone_number=f'+98914{abs(hash(schema_name + "3")) % 10000000:07d}',
        )

        movie = Movie.objects.create(
            title=f"Pay Movie {schema_name}",
            description="Test movie",
            genre=Movie.GenreChoices.DRAMA,
            duration_minutes=110,
        )

        with schema_context(tenant.schema_name):
            addr = Address.objects.create(province="Tehran", city="Tehran", full_address="Jordan")
            branch = CinemaBranch.objects.create(address=addr, branch_name="Pay Branch")
            hall = Hall.objects.create(branch=branch, name="Hall P", capacity=10)
            seats = [
                Seat.objects.create(hall=hall, row_label="B", seat_number=i) for i in range(1, 5)
            ]
            showtime = Showtime.objects.create(
                hall=hall,
                movie=movie,
                start_time=timezone.now() + timedelta(days=2),
                base_price=100000,
            )
            showtime_seats = [
                ShowtimeSeat.objects.create(showtime=showtime, seat=s, status="AVAILABLE")
                for s in seats
            ]

        def create_pending_order(
            order_number: str,
            seat_indices: list[int],
            final_amount=100000,
            status="PENDING",
        ):
            with schema_context(tenant.schema_name):
                order = Order.objects.create(
                    customer=customer,
                    order_number=order_number,
                    status=status,
                    total_amount=100000 * len(seat_indices),
                    discount_amount=0,
                    final_amount=final_amount,
                )
                chosen_seats = [showtime_seats[i] for i in seat_indices]
                for ss in chosen_seats:
                    ss.status = "RESERVED"
                    ss.save(update_fields=["status"])
                    Ticket.objects.create(order=order, showtime_seat=ss, price=100000)
                return order, chosen_seats

        return {
            "tenant": tenant,
            "domain": domain,
            "client": client,
            "user": user,
            "customer": customer,
            "other_user": other_user,
            "other_customer": other_customer,
            "non_customer": non_customer,
            "showtime": showtime,
            "showtime_seats": showtime_seats,
            "create_pending_order": create_pending_order,
        }

    return _setup
