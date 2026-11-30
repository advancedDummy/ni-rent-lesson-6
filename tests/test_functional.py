import pytest

from src.manager import Manager
from src.models import Parameters, Transfer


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


# ---------- Lista dłużników ----------

def debtor_names(manager, apartment_key, month, year):
    return [tenant.name for tenant in manager.get_debtors(apartment_key, month, year)]


def test_get_debtors_when_everyone_paid_enough():
    manager = Manager(Parameters())
    # styczeń 2025: każdy najemca przelał 2500 PLN, a czynsz to 1300-1500 PLN
    assert manager.get_debtors('apart-polanka', 1, 2025) == []


def test_get_debtors_when_nobody_paid():
    manager = Manager(Parameters())
    # luty 2025: brak przelewów, więc wszyscy są dłużnikami
    debtors = manager.get_debtors('apart-polanka', 2, 2025)
    assert len(debtors) == 3
    assert {t.name for t in debtors} == {'Jan Nowak', 'Adam Kowalski', 'Ewa Adamska'}


def test_get_debtors_sums_transfers_from_one_month():
    manager = Manager(Parameters())
    manager.transfers = [
        # Jan Nowak (czynsz 1500): 1000 + 500 = dokładnie czynsz -> nie dłużnik
        Transfer(amount_pln=1000.0, date='2025-03-02', settlement_year=2025, settlement_month=3, tenant='tenant-1'),
        Transfer(amount_pln=500.0, date='2025-03-10', settlement_year=2025, settlement_month=3, tenant='tenant-1'),
        # Adam Kowalski (czynsz 1400): 1399.99 -> dłużnik
        Transfer(amount_pln=1399.99, date='2025-03-03', settlement_year=2025, settlement_month=3, tenant='tenant-2'),
        # Ewa Adamska (czynsz 1300): przelew dotyczy innego miesiąca -> dłużnik
        Transfer(amount_pln=1300.0, date='2025-04-03', settlement_year=2025, settlement_month=4, tenant='tenant-3'),
    ]
    assert debtor_names(manager, 'apart-polanka', 3, 2025) == ['Adam Kowalski', 'Ewa Adamska']
    # ten sam miesiąc w innym roku nie jest brany pod uwagę
    assert len(manager.get_debtors('apart-polanka', 3, 2024)) == 3


def test_get_debtors_ignores_tenants_of_other_apartments():
    manager = Manager(Parameters())
    manager.tenants['tenant-4'] = manager.tenants['tenant-1'].model_copy(
        update={'name': 'Obcy Najemca', 'apartment': 'apart-inne'})
    assert 'Obcy Najemca' not in debtor_names(manager, 'apart-polanka', 2, 2025)


def test_get_debtors_for_nonexistent_apartment_and_invalid_month():
    manager = Manager(Parameters())
    assert manager.get_debtors('apart-nie-istnieje', 1, 2025) is None
    with pytest.raises(ValueError):
        manager.get_debtors('apart-polanka', 13, 2025)
    with pytest.raises(ValueError):
        manager.get_debtors('apart-polanka', 0, 2025)