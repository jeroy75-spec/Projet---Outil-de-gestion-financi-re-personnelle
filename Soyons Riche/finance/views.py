from datetime import date, datetime
from dateutil.relativedelta import relativedelta

from django.db.models import Sum, Count, Q
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404

from .models import Transaction, Category
from .forms import TransactionForm


def _month_bounds(d: date):
    start = d.replace(day=1)
    end = (start + relativedelta(months=1))
    return start, end


def dashboard(request):
    # mois courant via ?m=YYYY-MM
    m = request.GET.get("m")
    if m:
        y, mo = map(int, m.split("-"))
        cur = date(y, mo, 1)
    else:
        today = date.today()
        cur = today.replace(day=1)

    start, end = _month_bounds(cur)

    qs = Transaction.objects.select_related("category").filter(date__gte=start, date__lt=end).order_by("-date", "-id")
    categories = Category.objects.all().order_by("kind", "name")

    income = qs.filter(kind="income").aggregate(s=Sum("amount"))["s"] or 0
    expense = qs.filter(kind="expense").aggregate(s=Sum("amount"))["s"] or 0
    net = income - expense
    savings_rate = (net / income * 100) if income > 0 else 0

    income_count = qs.filter(kind="income").count()
    expense_count = qs.filter(kind="expense").count()

    # top dépenses par catégorie
    top_expenses = (qs.filter(kind="expense")
                    .values("category__name")
                    .annotate(total=Sum("amount"))
                    .order_by("-total")[:8])

    biggest_tx = qs.order_by("-amount").first() if qs.exists() else None

    # "moyenne/jour" (dépense / nb jours écoulés dans le mois si mois courant, sinon / nb jours du mois)
    if cur == date.today().replace(day=1):
        days = max(1, date.today().day)
    else:
        next_month = cur + relativedelta(months=1)
        days = (next_month - cur).days
    avg_daily_spend = (expense / days) if days else None

    # recap transactions (mois) - derniers 10
    recent_month_transactions = qs[:10]

    # Trend: 12 derniers mois (income/expense)
    trend_labels, trend_income, trend_expense = [], [], []
    for i in range(11, -1, -1):
        mstart = (cur - relativedelta(months=i)).replace(day=1)
        mend = (mstart + relativedelta(months=1))
        mqs = Transaction.objects.filter(date__gte=mstart, date__lt=mend)
        inc = mqs.filter(kind="income").aggregate(s=Sum("amount"))["s"] or 0
        exp = mqs.filter(kind="expense").aggregate(s=Sum("amount"))["s"] or 0
        trend_labels.append(mstart.strftime("%Y-%m"))
        trend_income.append(float(inc))
        trend_expense.append(float(exp))

    # Cat: dépenses par catégorie (mois)
    cat_agg = (qs.filter(kind="expense")
               .values("category__name")
               .annotate(total=Sum("amount"))
               .order_by("-total"))
    cat_labels = [r["category__name"] for r in cat_agg]
    cat_values = [float(r["total"] or 0) for r in cat_agg]

    prev_month = (cur - relativedelta(months=1)).strftime("%Y-%m")
    next_month = (cur + relativedelta(months=1)).strftime("%Y-%m")
    current_qs = cur.strftime("%Y-%m")

    ctx = {
        "month_label": cur.strftime("%B %Y"),
        "prev_qs": prev_month,
        "next_qs": next_month,
        "current_qs": current_qs,

        "transactions": list(qs),
        "categories": categories,

        "income": income,
        "expense": expense,
        "net": net,
        "savings_rate": savings_rate,
        "income_count": income_count,
        "expense_count": expense_count,
        "avg_daily_spend": avg_daily_spend,

        "top_expenses": list(top_expenses),
        "biggest_tx": biggest_tx,
        "recent_month_transactions": recent_month_transactions,

        "trend_labels": trend_labels,
        "trend_income": trend_income,
        "trend_expense": trend_expense,
        "cat_labels": cat_labels,
        "cat_values": cat_values,

        # si tu as budgets/goals, remplis-les ici
        "budgets": [],
        "goals": [],
    }
    return render(request, "finance/dashboard.html", ctx)


def add_transaction(request):
    if request.method == "POST":
        form = TransactionForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("finance:dashboard")
    else:
        form = TransactionForm()

    recent_transactions = Transaction.objects.select_related("category").order_by("-date", "-id")[:8]
    return render(request, "finance/add_transaction.html", {
        "form": form,
        "recent_transactions": recent_transactions,
    })


def transaction_list(request):
    qs = Transaction.objects.select_related("category").all().order_by("-date", "-id")
    categories = Category.objects.all().order_by("kind", "name")

    q = (request.GET.get("q") or "").strip()
    kind = (request.GET.get("kind") or "").strip()
    category_id = (request.GET.get("category") or "").strip()
    date_from = request.GET.get("date_from") or ""
    date_to = request.GET.get("date_to") or ""

    if q:
        qs = qs.filter(
            Q(note__icontains=q) |
            Q(category__name__icontains=q) |
            Q(amount__icontains=q)
        )

    if kind in ("income", "expense"):
        qs = qs.filter(kind=kind)

    if category_id.isdigit():
        qs = qs.filter(category_id=int(category_id))

    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)

    inc = qs.filter(kind="income").aggregate(s=Sum("amount"), c=Count("id"))
    exp = qs.filter(kind="expense").aggregate(s=Sum("amount"), c=Count("id"))
    income = inc["s"] or 0
    expense = exp["s"] or 0
    totals = {
        "income": income,
        "expense": expense,
        "net": income - expense,
        "income_count": inc["c"] or 0,
        "expense_count": exp["c"] or 0,
    }

    paginator = Paginator(qs, 25)
    page_number = request.GET.get("page") or 1
    page_obj = paginator.get_page(page_number)

    return render(request, "finance/transaction_list.html", {
        "page_obj": page_obj,
        "categories": categories,
        "totals": totals,
    })


def delete_transaction(request, pk):
    tx = get_object_or_404(Transaction, pk=pk)
    tx.delete()
    return redirect("finance:dashboard")


def export_transactions_csv(request):
    # export avec les mêmes filtres que la liste (optionnel, mais utile)
    qs = Transaction.objects.select_related("category").all().order_by("-date", "-id")

    q = (request.GET.get("q") or "").strip()
    kind = (request.GET.get("kind") or "").strip()
    category_id = (request.GET.get("category") or "").strip()
    date_from = request.GET.get("date_from") or ""
    date_to = request.GET.get("date_to") or ""
    m = request.GET.get("m")  # pour export depuis dashboard: YYYY-MM

    if m:
        y, mo = map(int, m.split("-"))
        cur = date(y, mo, 1)
        start, end = _month_bounds(cur)
        qs = qs.filter(date__gte=start, date__lt=end)

    if q:
        qs = qs.filter(Q(note__icontains=q) | Q(category__name__icontains=q) | Q(amount__icontains=q))
    if kind in ("income", "expense"):
        qs = qs.filter(kind=kind)
    if category_id.isdigit():
        qs = qs.filter(category_id=int(category_id))
    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)

    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = 'attachment; filename="transactions.csv"'
    resp.write("date,kind,category,amount,note\n")
    for t in qs:
        cat = (t.category.name if t.category_id else "")
        note = (t.note or "").replace('"', '""')
        resp.write(f'{t.date},{t.kind},"{cat}",{t.amount},"{note}"\n')
    return resp

from django.shortcuts import render, redirect
from .forms import CategoryForm

def add_category(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("finance:dashboard")
    else:
        form = CategoryForm()

    return render(request, "finance/add_category.html", {"form": form})
from django.shortcuts import render, redirect
from .forms import CategoryForm

def add_category(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("finance:dashboard")
    else:
        form = CategoryForm()

    return render(request, "finance/add_category.html", {"form": form})
