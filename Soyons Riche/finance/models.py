from __future__ import annotations

from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


def current_month_start():
    """Retourne la date du 1er jour du mois courant (timezone-aware)."""
    today = timezone.localdate()
    return today.replace(day=1)


class Category(models.Model):
    KIND_CHOICES = (
        ("income", "Revenu"),
        ("expense", "Dépense"),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=80)

    # Optionnel mais utile : permet de filtrer revenus/dépenses
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default="expense")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["kind", "name"]
        constraints = [
            models.UniqueConstraint(fields=["user", "name"], name="uniq_category_user_name")
        ]

    def __str__(self):
        return f"{self.name} ({self.kind})"


class Transaction(models.Model):
    TYPE_CHOICES = (
        ("income", "Revenu"),
        ("expense", "Dépense"),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )

    date = models.DateField(default=timezone.localdate)

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    # IMPORTANT: tes views utilisent transaction_type
    transaction_type = models.CharField(max_length=10, choices=TYPE_CHOICES)

    # IMPORTANT: ton dashboard.html utilise t.description
    description = models.CharField(max_length=200, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
        indexes = [
            models.Index(fields=["user", "date"]),
            models.Index(fields=["user", "transaction_type"]),
        ]

    def __str__(self):
        return f"{self.user} {self.transaction_type} {self.amount} ({self.date})"


class Budget(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="budgets",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="budgets",
    )

    # IMPORTANT: tes views utilisent b.month, et on veut éviter l'erreur migration non-null
    month = models.DateField(default=current_month_start)

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-month", "category__name"]
        constraints = [
            models.UniqueConstraint(fields=["user", "category", "month"], name="uniq_budget_user_cat_month")
        ]
        indexes = [
            models.Index(fields=["user", "month"]),
        ]

    @property
    def month_label(self) -> str:
        # ex: "2026-01"
        return self.month.strftime("%Y-%m")

    def __str__(self):
        return f"{self.user} - {self.category.name} - {self.month_label} - {self.amount}"
