from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=200)
    birth_date = models.DateField()
    iin = models.CharField(max_length=12, unique=True)

    def __str__(self):
        return self.full_name

class CreditProduct(models.Model):
    PRODUCT_TYPES = [
        ('microloan', 'Микрозайм'),
        ('credit', 'Кредит'),
        ('business', 'Финансирование бизнеса'),
        ('refinance', 'Рефинансирование'),
        ('mortgage', 'Ипотека'),
        ('auto', 'Автокредит'),
    ]
    name = models.CharField(max_length=100)
    product_type = models.CharField(max_length=30, choices=PRODUCT_TYPES)
    max_amount = models.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    max_term_months = models.IntegerField(default=12)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name

class Application(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'На рассмотрении'),
        ('Approved', 'Одобрено'),
        ('Rejected', 'Отказано'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    client_name = models.CharField(max_length=200)
    client_email = models.EmailField()
    product = models.ForeignKey(CreditProduct, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    term_months = models.IntegerField(default=12)
    purpose = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.client_name} — {self.amount} ₸"

class TransactionLog(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE)
    action = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.application} — {self.action}"


class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.user.username} — {self.balance} ₸"

class WalletTransaction(models.Model):
    TYPE_CHOICES = [
        ('deposit', 'Зачисление'),
        ('withdraw', 'Вывод на карту'),
        ('deduction', 'Списание'),
    ]
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    description = models.CharField(max_length=300, blank=True)
    card_number = models.CharField(max_length=16, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.transaction_type} — {self.amount} ₸"

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} — {self.message[:40]}"