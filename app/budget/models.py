import calendar
from dataclasses import dataclass
from datetime import date

@dataclass
class Month:
    id: int
    year: int
    month: int
    budget_food: float
    budget_pocket: float
    carry_food: float
    carry_pocket: float
    meals_per_day: int

    def days(self) -> list[date]:
        """
        Retourne la liste des jours du mois.
        """
        n = calendar.monthrange(self.year, self.month)[1]
        return [date(self.year, self.month, d) for d in range(1, n + 1)]

@dataclass
class Transaction:
    id: int
    month_id: int
    envelope: str
    category: str
    label: str
    amount: float
    day: date
    is_supplement: bool