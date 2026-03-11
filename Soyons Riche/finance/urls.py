from django.urls import path
from . import views

app_name = "finance"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path("add/", views.add_transaction, name="add_transaction"),
    path("tx/<int:pk>/delete/", views.delete_transaction, name="delete_transaction"),

    path("categories/add/", views.add_category, name="add_category"),

    path("budgets/", views.budget_list, name="budget_list"),
    path("budgets/new/", views.budget_create, name="budget_create"),
    path("budgets/<int:pk>/", views.budget_detail, name="budget_detail"),
    path("budgets/<int:pk>/edit/", views.budget_update, name="budget_update"),
    path("budgets/<int:pk>/delete/", views.budget_delete, name="budget_delete"),
    path("transactions/", views.transaction_list, name="transaction_list"),

]
from django.urls import path
from . import views

app_name = "finance"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path("transactions/", views.transaction_list, name="transaction_list"),
    path("transactions/add/", views.add_transaction, name="add_transaction"),
    path("transactions/<int:pk>/delete/", views.delete_transaction, name="delete_transaction"),

    path("export/transactions.csv", views.export_transactions_csv, name="export_transactions_csv"),

    path("categories/add/", views.add_category, name="add_category"),
]
