from rest_framework import generics, status, permissions
from rest_framework.response import Response
from django.conf import settings
from django.contrib.auth import get_user_model
from .serializers import (
    UserRegistrations,
    EmailJWTLoginSerializers,
    UsernameJwtLoginSerializers,
    VerifyOTPLoginSerializer,
    RequestOTPSerializer,
    CookieTokenRefreshSerializer,
)

from profiles.models import Customer, Manager, Staff
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.exceptions import InvalidToken

User = get_user_model()


class UserRegistrationApiView(generics.GenericAPIView):
    """Register a new user account.

    Accepts `username`, `email`, `password`, `confirm_password`, and `phone_number`.
    Publicly accessible (`AllowAny`).
    """

    serializer_class = UserRegistrations
    permission_classes = [permissions.AllowAny]
    queryset = User.objects.all()

    def post(self, request, *args, **kwargs):
        """Validate input and create a new user account."""
        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response({"detail": "کاربر با موفقیت ثبت‌نام شد."}, status=status.HTTP_201_CREATED)


class EmailJwtLoginApiView(TokenObtainPairView):
    """Authenticate a user via email and password and issue HttpOnly JWT cookies.

    Sets `access_token` and `refresh_token` cookies scoped to `COOKIE_DOMAIN`
    and returns `user_id` along with a role-based `redirect_url` (`manager`,
    `staff`, `customer`, or `None`).
    """

    serializer_class = EmailJWTLoginSerializers
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        """Authenticate credentials, resolve user role, and attach JWT cookies."""
        redirect_url = None
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.user
        data = serializer.validated_data
        access_token = data["access"]
        refresh_token = data["refresh"]

        if Manager.objects.filter(user=user).exists():
            redirect_url = "manager"

        elif Staff.objects.filter(user=user).exists():
            redirect_url = "staff"

        elif Customer.objects.filter(user=user).exists():
            redirect_url = "customer"

        response = Response(
            {
                "user_id": user.id,
                "redirect_url": redirect_url,
            },
            status=status.HTTP_200_OK,
        )
        simple_jwt_settings = getattr(settings, "SIMPLE_JWT", {})
        response.set_cookie(
            key=simple_jwt_settings.get("AUTH_COOKIE", "access_token"),
            value=access_token,
            max_age=int(simple_jwt_settings.get("ACCESS_TOKEN_LIFETIME").total_seconds()),
            secure=simple_jwt_settings.get("AUTH_COOKIE_SECURE", False),
            httponly=simple_jwt_settings.get("AUTH_COOKIE_HTTP_ONLY", True),
            samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
            path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
            domain=settings.COOKIE_DOMAIN,
        )

        response.set_cookie(
            key=simple_jwt_settings.get("AUTH_COOKIE_REFRESH", "refresh_token"),
            value=refresh_token,
            max_age=int(simple_jwt_settings.get("REFRESH_TOKEN_LIFETIME").total_seconds()),
            secure=simple_jwt_settings.get("AUTH_COOKIE_SECURE", False),
            httponly=simple_jwt_settings.get("AUTH_COOKIE_HTTP_ONLY", True),
            samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
            path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
            domain=settings.COOKIE_DOMAIN,
        )

        return response


class UsernameJwtLoginAPIview(generics.GenericAPIView):
    """Authenticate a user via username and password and issue HttpOnly JWT cookies.

    Sets `access_token` and `refresh_token` cookies scoped to `COOKIE_DOMAIN`
    and returns `user_id` along with a role-based `redirect_url`.
    """

    serializer_class = UsernameJwtLoginSerializers
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        """Authenticate credentials, resolve user role, and attach JWT cookies."""
        redirect_url = None
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.user
        tokens = serializer.validated_data

        access_token = tokens["access"]
        refresh_token = tokens["refresh"]

        if Manager.objects.filter(user=user).exists():
            redirect_url = "manager"
        elif Staff.objects.filter(user=user).exists():
            redirect_url = "staff"
        elif Customer.objects.filter(user=user).exists():
            redirect_url = "customer"

        response = Response(
            {"user_id": user.id, "redirect_url": redirect_url},
            status=status.HTTP_200_OK,
        )

        simple_jwt_settings = getattr(settings, "SIMPLE_JWT", {})

        response.set_cookie(
            key=simple_jwt_settings.get("AUTH_COOKIE", "access_token"),
            value=access_token,
            max_age=int(simple_jwt_settings.get("ACCESS_TOKEN_LIFETIME").total_seconds()),
            secure=simple_jwt_settings.get("AUTH_COOKIE_SECURE", False),
            httponly=simple_jwt_settings.get("AUTH_COOKIE_HTTP_ONLY", True),
            samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
            path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
            domain=settings.COOKIE_DOMAIN,
        )

        response.set_cookie(
            key=simple_jwt_settings.get("AUTH_COOKIE_REFRESH", "refresh_token"),
            value=refresh_token,
            max_age=int(simple_jwt_settings.get("REFRESH_TOKEN_LIFETIME").total_seconds()),
            secure=simple_jwt_settings.get("AUTH_COOKIE_SECURE", False),
            httponly=simple_jwt_settings.get("AUTH_COOKIE_HTTP_ONLY", True),
            samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
            path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
            domain=settings.COOKIE_DOMAIN,
        )

        return response


class CheckUserLoginApiview(generics.GenericAPIView):
    """Return authenticated user profile, role, and tenant-scoped permissions."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        tenant = getattr(request, "tenant", None)
        is_tenant = bool(tenant and tenant.schema_name != "public")

        role = "customer"
        if user.is_superuser:
            role = "superuser"
        elif Manager.objects.filter(user=user).exists():
            role = "manager"
        elif Staff.objects.filter(user=user, is_active=True).exists():
            role = "staff"

        is_tenant_manager = False
        is_tenant_staff = False
        managed_branch_ids = []
        tenant_data = None

        if is_tenant:
            tenant_data = {
                "id": tenant.id,
                "name": tenant.name,
                "schema_name": tenant.schema_name,
            }
            manager_profile = getattr(user, "manager_profile", None)
            if user.is_superuser or (
                manager_profile and getattr(tenant, "manager_id", None) == manager_profile.id
            ):
                is_tenant_manager = True

            staff_profile = getattr(user, "staff_profile", None)
            if staff_profile and staff_profile.is_active and staff_profile.cinema_id == tenant.id:
                is_tenant_staff = True
                from operations.models import CinemaBranch

                managed_branch_ids = list(
                    CinemaBranch.objects.filter(
                        branch_admins__user=user,
                        branch_admins__is_active=True,
                    ).values_list("id", flat=True)
                )

        return Response(
            {
                "detail": user.username,
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "phone_number": getattr(user, "phone_number", None),
                "role": role,
                "is_tenant_manager": is_tenant_manager,
                "is_tenant_staff": is_tenant_staff,
                "managed_branch_ids": managed_branch_ids,
                "tenant": tenant_data,
            }
        )

class LogoutApiView(generics.GenericAPIView):
    """Log out an authenticated user by clearing JWT access and refresh cookies."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        """Delete JWT cookies from the client browser and return confirmation."""
        response = Response({"detail": "با موفقیت خارج شدید."}, status=status.HTTP_200_OK)
        simple_jwt_settings = getattr(settings, "SIMPLE_JWT", {})
        response.delete_cookie(
            key=simple_jwt_settings.get("AUTH_COOKIE", "access_token"),
            path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
            samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
            domain=settings.COOKIE_DOMAIN,
        )

        response.delete_cookie(
            key=simple_jwt_settings.get("AUTH_COOKIE_REFRESH", "refresh_token"),
            path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
            samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
            domain=settings.COOKIE_DOMAIN,
        )
        return response


class CookieTokenRefreshApiView(TokenRefreshView):
    """Refresh JWT tokens using the HttpOnly refresh cookie and rotate response cookies."""

    serializer_class = CookieTokenRefreshSerializer

    def post(self, request, *args, **kwargs):
        """Validate refresh cookie and issue updated access (and optional refresh) cookies."""
        serializer = self.get_serializer(data=request.data)

        try:
            serializer.is_valid(raise_exception=True)
        except Exception as e:
            raise InvalidToken(e.detail)

        tokens = serializer.validated_data

        response = Response({"detail": "توکن با موفقیت تمدید شد."}, status=status.HTTP_200_OK)

        simple_jwt_settings = getattr(settings, "SIMPLE_JWT", {})

        if "access" in tokens:
            response.set_cookie(
                key=simple_jwt_settings.get("AUTH_COOKIE", "access_token"),
                value=tokens["access"],
                max_age=int(simple_jwt_settings.get("ACCESS_TOKEN_LIFETIME").total_seconds()),
                secure=simple_jwt_settings.get("AUTH_COOKIE_SECURE", False),
                httponly=simple_jwt_settings.get("AUTH_COOKIE_HTTP_ONLY", True),
                samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
                path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
            )

        if "refresh" in tokens:
            response.set_cookie(
                key=simple_jwt_settings.get("AUTH_COOKIE_REFRESH", "refresh_token"),
                value=tokens["refresh"],
                max_age=int(simple_jwt_settings.get("REFRESH_TOKEN_LIFETIME").total_seconds()),
                secure=simple_jwt_settings.get("AUTH_COOKIE_SECURE", False),
                httponly=simple_jwt_settings.get("AUTH_COOKIE_HTTP_ONLY", True),
                samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
                path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
            )

        return response


class RequestOTPApiView(generics.GenericAPIView):
    """Generate and dispatch a 6-digit login OTP for a registered phone number."""

    serializer_class = RequestOTPSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        """Create an OTP code for the requested phone number and log it for delivery."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        otp_obj = serializer.validated_data["otp_obj"]
        print("\n" + "=" * 40)
        print(f" OTP CODE FOR {otp_obj.user.phone_number}: {otp_obj.code} ")
        print("=" * 40 + "\n")
        return Response({"detail": "کد تایید با موفقیت ارسال شد."}, status=status.HTTP_200_OK)


class VerifyOTPLoginApiView(generics.GenericAPIView):
    """Verify a phone OTP code and authenticate the user with HttpOnly JWT cookies."""

    serializer_class = VerifyOTPLoginSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        """Validate the OTP, resolve user role, and attach JWT cookies to the response."""
        redirect_url = None
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.user
        tokens = serializer.validated_data

        access_token = tokens["access"]
        refresh_token = tokens["refresh"]

        if Manager.objects.filter(user=user).exists():
            redirect_url = "manager"
        elif Staff.objects.filter(user=user).exists():
            redirect_url = "staff"
        elif Customer.objects.filter(user=user).exists():
            redirect_url = "customer"

        response = Response(
            {"user_id": user.id, "redirect_url": redirect_url},
            status=status.HTTP_200_OK,
        )
        simple_jwt_settings = getattr(settings, "SIMPLE_JWT", {})

        response.set_cookie(
            key=simple_jwt_settings.get("AUTH_COOKIE", "access_token"),
            value=access_token,
            max_age=int(simple_jwt_settings.get("ACCESS_TOKEN_LIFETIME").total_seconds()),
            secure=simple_jwt_settings.get("AUTH_COOKIE_SECURE", False),
            httponly=simple_jwt_settings.get("AUTH_COOKIE_HTTP_ONLY", True),
            samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
            path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
        )

        response.set_cookie(
            key=simple_jwt_settings.get("AUTH_COOKIE_REFRESH", "refresh_token"),
            value=refresh_token,
            max_age=int(simple_jwt_settings.get("REFRESH_TOKEN_LIFETIME").total_seconds()),
            secure=simple_jwt_settings.get("AUTH_COOKIE_SECURE", False),
            httponly=simple_jwt_settings.get("AUTH_COOKIE_HTTP_ONLY", True),
            samesite=simple_jwt_settings.get("AUTH_COOKIE_SAMESITE", "Lax"),
            path=simple_jwt_settings.get("AUTH_COOKIE_PATH", "/"),
        )

        return response
