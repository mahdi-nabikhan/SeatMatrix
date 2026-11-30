from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django_redis import get_redis_connection
from django_tenants.utils import schema_context

from cinemas.models import Movie
from operations.models import Address, CinemaBranch, Hall, Seat, Showtime, ShowtimeSeat
from profiles.models import Customer

User = get_user_model()


def order_url(name: str, **kwargs) -> str:
    """Resolve an orders URL regardless of whether core/urls.py applies a namespace."""
    for candidate in (name, f"orders:{name}", f"orders-v1:{name}"):
        try:
            return reverse(candidate, kwargs=kwargs)
        except NoReverseMatch:
            continue
    raise NoReverseMatch(f"Could not resolve orders URL: {name}")


@pytest.fixture
def setup_order_env(make_tenant, db):
    """Provision a tenant with two customers, a showtime, and 4 AVAILABLE seats, cleaning Redis after."""
    created_schemas = []

    def _setup(schema_name="test_ord", cinema_name="Order Cinema", host="ord.lvh.me"):
        tenant, domain, client = make_tenant(schema_name, cinema_name, host)
        created_schemas.append(schema_name)

        user1 = User.objects.create_user(
            username=f"{schema_name}_c1",
            email=f"{schema_name}_c1@example.com",
            password="StrongPassword123!",
            phone_number=f'+98918{abs(hash(schema_name + "1")) % 10000000:07d}',
        )
        customer1, _ = Customer.objects.get_or_create(user=user1)

        user2 = User.objects.create_user(
            username=f"{schema_name}_c2",
            email=f"{schema_name}_c2@example.com",
            password="StrongPassword123!",
            phone_number=f'+98919{abs(hash(schema_name + "2")) % 10000000:07d}',
        )
        customer2, _ = Customer.objects.get_or_create(user=user2)

        non_customer_user = User.objects.create_user(
            username=f"{schema_name}_nc",
            email=f"{schema_name}_nc@example.com",
            password="StrongPassword123!",
            phone_number=f'+98910{abs(hash(schema_name + "3")) % 10000000:07d}',
        )

        movie = Movie.objects.create(
            title=f"Order Movie {schema_name}",
            description="Test movie",
            genre=Movie.GenreChoices.ACTION,
            duration_minutes=120,
        )

        with schema_context(tenant.schema_name):
            addr = Address.objects.create(province="Tehran", city="Tehran", full_address="Valiasr")
            branch = CinemaBranch.objects.create(address=addr, branch_name="Order Branch")
            hall = Hall.objects.create(branch=branch, name="Hall O", capacity=10)
            seats = [
                Seat.objects.create(hall=hall, row_label="A", seat_number=i, is_vip=(i == 1))
                for i in range(1, 5)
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

        return {
            "tenant": tenant,
            "domain": domain,
            "client": client,
            "user1": user1,
            "customer1": customer1,
            "user2": user2,
            "customer2": customer2,
            "non_customer_user": non_customer_user,
            "showtime": showtime,
            "showtime_seats": showtime_seats,
        }

    yield _setup

    redis_conn = get_redis_connection("default")
    for schema in created_schemas:
        keys = redis_conn.keys(f"{schema}:*")
        if keys:
            redis_conn.delete(*keys)
