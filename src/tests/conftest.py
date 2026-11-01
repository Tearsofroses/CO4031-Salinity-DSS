import pytest

from models import zone_plan


@pytest.fixture(autouse=True)
def _restore_price_volatility():
    # The app sets the rice price sd from the warehouse; keep tests independent of each other.
    saved = dict(zone_plan.PRICE_SD)
    yield
    zone_plan.PRICE_SD.clear()
    zone_plan.PRICE_SD.update(saved)
