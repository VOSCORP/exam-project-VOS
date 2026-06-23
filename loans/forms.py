from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile, Application

class RegisterForm(UserCreationForm):
    full_name = forms.CharField(max_length=200, label='ФИО')
    birth_date = forms.DateField(
        label='Дата рождения',
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    iin = forms.CharField(max_length=12, min_length=12, label='ИИН (12 цифр)')

    class Meta:
        model = User
        fields = ['username', 'password1', 'password2']

    def clean_iin(self):
        iin = self.cleaned_data['iin']
        if not iin.isdigit():
            raise forms.ValidationError('ИИН должен содержать только цифры')
        return iin

class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['product', 'amount', 'term_months', 'purpose']
        labels = {
            'product': 'Продукт',
            'amount': 'Сумма (₸)',
            'term_months': 'Срок (месяцев)',
            'purpose': 'Цель займа',
        }
        widgets = {
            'purpose': forms.Textarea(attrs={'rows': 3}),
        }