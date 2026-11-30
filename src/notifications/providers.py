import logging

logger = logging.getLogger(__name__)


class BaseSMSProvider:
    """Abstract base interface for SMS delivery providers."""

    name = "Base"

    def send(self, *, phone_number: str, message: str) -> dict:
        """Send an SMS message and return a dict with `success` and `response`."""
        raise NotImplementedError


class MockSMSProvider(BaseSMSProvider):
    """Console-logging SMS provider used in development and test environments."""

    name = "MockSMS"

    def send(self, *, phone_number: str, message: str) -> dict:
        """Log the outgoing SMS payload and simulate a successful delivery."""
        logger.info("[MOCK SMS] To: %s | Message: %s", phone_number, message)
        return {
            "success": True,
            "response": "Simulated SMS logged in console.",
        }


def get_sms_provider() -> BaseSMSProvider:
    """Return the configured SMS provider instance."""
    return MockSMSProvider()
