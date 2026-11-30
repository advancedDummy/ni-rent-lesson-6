import pytest

from src.manager import Manager
from src.models import Parameters


def test_tenants_total_due_equals_apartment_costs():
    manager = Manager(Parameters())

    # (rok, miesiąc, spodziewany koszt mieszkania) - miesiąc z rachunkami i bez
    for year, month, expected_costs in [(2025, 1, 910.0), (2024, 1, 0.0)]:
        apartment_settlement = manager.get_settlement('apart-polanka', year, month)
        tenants_settlements = manager.create_tenants_settlements(apartment_settlement)

        assert len(tenants_settlements) == 3
        tenants_total = sum(ts.total_due_pln for ts in tenants_settlements)
        assert tenants_total == pytest.approx(apartment_settlement.total_due_pln)
        assert tenants_total == pytest.approx(manager.get_apartment_costs('apart-polanka', year, month))
        assert tenants_total == pytest.approx(expected_costs)


def test_tenants_total_due_equals_apartment_costs_for_fewer_tenants():
    manager = Manager(Parameters())
    del manager.tenants['tenant-1']

    apartment_settlement = manager.get_settlement('apart-polanka', 2025, 1)
    tenants_settlements = manager.create_tenants_settlements(apartment_settlement)

    assert len(tenants_settlements) == 2
    assert sum(ts.total_due_pln for ts in tenants_settlements) == pytest.approx(910.0)