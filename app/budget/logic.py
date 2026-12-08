# app/budget/logic.py
from datetime import date


def food_summary(month, transactions, overrides: dict[date, int],
                 today: date, include_today: bool = True) -> dict:
    """
    Résumé de l'enveloppe Nourriture pour un mois.

    :param month: le mois (budget, report, repas par jour par défaut)
    :param transactions: opérations du mois
    :param overrides: {date: nombre de repas} pour les jours modifiés au calendrier
    :param today: date du jour
    :param include_today: compter aujourd'hui dans les jours restants
    """
    budget = month.budget_food + month.carry_food
    supplements = sum(t.amount for t in transactions
                      if t.envelope == "food" and t.is_supplement)
    spent = sum(t.amount for t in transactions
                if t.envelope == "food" and not t.is_supplement)
    remaining = budget + supplements - spent

    remaining_days = [
        d for d in month.days()
        if d > today or (d == today and include_today)
    ]
    days_left = len(remaining_days)
    meals_left = sum(overrides.get(d, month.meals_per_day) for d in remaining_days)

    return {
        "remaining": round(remaining, 2),
        "days_left": days_left,
        "meals_left": meals_left,
        "per_day": round(remaining / days_left, 2) if days_left else 0,
        "per_meal": round(remaining / meals_left, 2) if meals_left else 0,
    }