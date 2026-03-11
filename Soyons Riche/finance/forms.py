from django import forms
from django.utils import timezone
from .models import Budget, Category, Transaction


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ["category", "date", "amount"]  # <- aucun kind/note ici
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        if not self.initial.get("date") and (not self.instance or not getattr(self.instance, "pk", None)):
            self.initial["date"] = timezone.localdate()

        self.fields["amount"].widget.attrs.update({"step": "0.01", "min": "0"})
        self.fields["category"].widget.attrs.setdefault("class", "input")
        self.fields["amount"].widget.attrs.setdefault("class", "input")
        self.fields["date"].widget.attrs.setdefault("class", "input")

        if user:
            self.fields["category"].queryset = Category.objects.filter(user=user).order_by("name")
        else:
            self.fields["category"].queryset = Category.objects.none()


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]  # <- safe

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault("class", "input")


class BudgetForm(forms.ModelForm):
    month = forms.DateField(
        widget=forms.DateInput(attrs={"type": "month", "class": "input"}),
        help_text="Choisis un mois (YYYY-MM)."
    )

    class Meta:
        model = Budget
        fields = ["category", "month", "amount"]

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        self.fields["category"].widget.attrs.update({"class": "input"})
        self.fields["amount"].widget.attrs.update({"class": "input", "step": "0.01", "min": "0"})

        if user:
            self.fields["category"].queryset = Category.objects.filter(user=user).order_by("name")
        else:
            self.fields["category"].queryset = Category.objects.none()

    def clean_month(self):
        m = self.cleaned_data["month"]
        return m.replace(day=1)
from django import forms
from .models import Category

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "kind"]
