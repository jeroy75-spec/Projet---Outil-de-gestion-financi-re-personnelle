from django.contrib import admin
from .models import Category, Transaction, Budget


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "user")
    search_fields = ("name",)
    list_filter = ("user",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "date", "amount", "category")
    list_filter = ("user", "date")
    search_fields = ("description",)
    autocomplete_fields = ("category",)


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "category", "month", "amount")
    list_filter = ("user", "month")
    autocomplete_fields = ("category",)
