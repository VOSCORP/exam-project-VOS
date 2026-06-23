from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.http import JsonResponse
from datetime import date
from .models import Profile, CreditProduct, Application, TransactionLog, Wallet, WalletTransaction, Notification
from .forms import RegisterForm, ApplicationForm
from django.db import connection
import json
from django.db.models import Count
from django.db.models.functions import ExtractHour

def get_or_create_wallet(user):
    wallet, _ = Wallet.objects.get_or_create(user=user)
    return wallet

def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            Profile.objects.create(
                user=user,
                full_name=form.cleaned_data['full_name'],
                birth_date=form.cleaned_data['birth_date'],
                iin=form.cleaned_data['iin'],
            )
            Wallet.objects.create(user=user)
            login(request, user)
            Notification.objects.create(
                user=user,
                message='Добро пожаловать в MFO Platform! Аккаунт успешно создан.'
            )
            return redirect('application_list')
    else:
        form = RegisterForm()
    return render(request, 'loans/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('application_list')
    else:
        form = AuthenticationForm()
    return render(request, 'loans/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def profile_view(request):
    apps = Application.objects.filter(user=request.user).order_by('-created_at')
    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        profile = None
    wallet = get_or_create_wallet(request.user)
    return render(request, 'loans/profile.html', {'profile': profile, 'apps': apps, 'wallet': wallet})

def application_list(request):
    applications = Application.objects.all().order_by('-created_at')
    total = applications.count()
    approved = applications.filter(status='Approved').count()
    pending = applications.filter(status='Pending').count()
    return render(request, 'loans/list.html', {
        'applications': applications,
        'total': total,
        'approved': approved,
        'pending': pending,
    })

@login_required
def apply(request):
    if request.method == 'POST':
        form = ApplicationForm(request.POST)
        if form.is_valid():
            app = form.save(commit=False)
            app.user = request.user
            try:
                app.client_name = request.user.profile.full_name
            except Profile.DoesNotExist:
                app.client_name = request.user.username
            app.client_email = request.user.email
            app.status = 'Pending'
            app.save()
            TransactionLog.objects.create(
                application=app,
                action=f'Заявка подана пользователем {request.user.username}'
            )
            Notification.objects.create(
                user=request.user,
                message=f'Ваша заявка #{app.id} на {app.product.name} ({app.amount} ₸) принята и находится на рассмотрении.'
            )
            messages.success(request, 'Заявка успешно подана!')
            return redirect('application_list')
    else:
        form = ApplicationForm()
    return render(request, 'loans/apply.html', {'form': form})

@login_required
def approve(request, pk):
    app = get_object_or_404(Application, pk=pk)
    try:
        profile = app.user.profile
        birth_date = profile.birth_date
        age = date.today().year - birth_date.year
    except Exception:
        age = 30
    if age < 25:
        credit_limit = 50000
    elif age < 40:
        credit_limit = 150000
    else:
        credit_limit = 300000

    app.status = 'Approved'
    app.save()
    TransactionLog.objects.create(
        application=app,
        action=f'Одобрено. Возраст клиента: {age} лет. Кредитный лимит: {credit_limit} ₸'
    )
    # зачисляем на кошелёк
    wallet = get_or_create_wallet(app.user)
    wallet.balance += app.amount
    wallet.save()
    WalletTransaction.objects.create(
        wallet=wallet,
        transaction_type='deposit',
        amount=app.amount,
        description=f'Зачисление по заявке #{app.id} — {app.product.name}'
    )
    Notification.objects.create(
        user=app.user,
        message=f'🎉 Ваша заявка #{app.id} одобрена! {app.amount} ₸ зачислено на ваш кошелёк.'
    )
    return redirect('application_list')

@login_required
def reject(request, pk):
    app = get_object_or_404(Application, pk=pk)
    app.status = 'Rejected'
    app.save()
    TransactionLog.objects.create(application=app, action='Заявка отклонена')
    Notification.objects.create(
        user=app.user,
        message=f'❌ К сожалению, ваша заявка #{app.id} на {app.product.name} была отклонена.'
    )
    return redirect('application_list')

def application_detail(request, pk):
    app = get_object_or_404(Application, pk=pk)
    logs = TransactionLog.objects.filter(application=app).order_by('-created_at')
    return render(request, 'loans/detail.html', {'app': app, 'logs': logs})

@login_required
def wallet_view(request):
    wallet = get_or_create_wallet(request.user)
    transactions = wallet.transactions.all().order_by('-created_at')
    error = None

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'withdraw':
            amount = request.POST.get('amount', '').strip()
            card = request.POST.get('card_number', '').strip()
            try:
                amount = int(amount)
                if not card.isdigit() or len(card) != 16:
                    error = 'Введите корректный номер карты (16 цифр)'
                elif amount <= 0:
                    error = 'Сумма должна быть больше 0'
                elif amount > wallet.balance:
                    error = f'Недостаточно средств. Баланс: {wallet.balance} ₸'
                else:
                    wallet.balance -= amount
                    wallet.save()
                    WalletTransaction.objects.create(
                        wallet=wallet,
                        transaction_type='withdraw',
                        amount=amount,
                        card_number=card,
                        description=f'Вывод на карту **** {card[-4:]}'
                    )
                    Notification.objects.create(
                        user=request.user,
                        message=f'💳 Выведено {amount} ₸ на карту **** {card[-4:]}'
                    )
                    messages.success(request, f'Успешно выведено {amount} ₸ на карту **** {card[-4:]}')
                    return redirect('wallet')
            except ValueError:
                error = 'Введите корректную сумму'

    return render(request, 'loans/wallet.html', {
        'wallet': wallet,
        'transactions': transactions,
        'error': error,
    })

@login_required
def notifications_view(request):
    notifs = Notification.objects.filter(user=request.user).order_by('-created_at')
    notifs.filter(is_read=False).update(is_read=True)
    return render(request, 'loans/notifications.html', {'notifs': notifs})

@login_required
def notifications_count(request):
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({'count': count})


@login_required
def sql_analytics(request):
    # SQL-запрос: кредитные продукты где сумма выданных займов
    # за текущий год превышает среднее по всем продуктам
    # GROUP BY + HAVING + подзапрос
    query = """
        SELECT 
            cp.name,
            cp.product_type,
            COUNT(a.id) as total_applications,
            SUM(a.amount) as total_amount,
            AVG(a.amount) as avg_amount
        FROM loans_application a
        JOIN loans_creditproduct cp ON a.product_id = cp.id
        WHERE a.status = 'Approved'
        AND strftime('%Y', a.created_at) = strftime('%Y', 'now')
        GROUP BY cp.id, cp.name, cp.product_type
        HAVING SUM(a.amount) > (
            SELECT AVG(sub.total)
            FROM (
                SELECT SUM(a2.amount) as total
                FROM loans_application a2
                WHERE a2.status = 'Approved'
                GROUP BY a2.product_id
            ) sub
        )
        ORDER BY total_amount DESC
    """
    with connection.cursor() as cursor:
        cursor.execute(query)
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()

    results = [dict(zip(columns, row)) for row in rows]
    return render(request, 'loans/sql_analytics.html', {'results': results, 'query': query})


@login_required
def analytics_view(request):
    from django.db.models import Count, Q
    from django.db.models.functions import ExtractHour
    import math

    # График 1 — заявки по часам
    hours_data = (
        Application.objects
        .annotate(hour=ExtractHour('created_at'))
        .values('hour')
        .annotate(count=Count('id'))
        .order_by('hour')
    )
    hours_labels = [f"{i:02d}:00" for i in range(24)]
    hours_counts = [0] * 24
    for item in hours_data:
        if item['hour'] is not None:
            hours_counts[item['hour']] = item['count']

    # График 2 — процент отказов по продуктам
    products = CreditProduct.objects.all()
    product_labels = []
    rejection_rates = []
    for p in products:
        total = Application.objects.filter(product=p).count()
        rejected = Application.objects.filter(product=p, status='Rejected').count()
        if total > 0:
            product_labels.append(p.name)
            rejection_rates.append(round(rejected / total * 100, 1))

    # Фрод-мониторинг — стандартное отклонение
    all_amounts = [float(a) for a in Application.objects.values_list('amount', flat=True)]
    fraud_alerts = []
    if all_amounts:
        mean = sum(all_amounts) / len(all_amounts)
        variance = sum((x - mean) ** 2 for x in all_amounts) / len(all_amounts)
        std_dev = math.sqrt(variance)
        threshold = mean + 2 * std_dev

        suspicious = Application.objects.filter(amount__gte=threshold).order_by('-amount')[:10]
        fraud_alerts = suspicious
        std_info = {
            'mean': round(mean, 0),
            'std_dev': round(std_dev, 0),
            'threshold': round(threshold, 0),
        }
    else:
        std_info = None

    return render(request, 'loans/analytics.html', {
        'hours_labels': json.dumps(hours_labels),
        'hours_counts': json.dumps(hours_counts),
        'product_labels': json.dumps(product_labels),
        'rejection_rates': json.dumps(rejection_rates),
        'fraud_alerts': fraud_alerts,
        'std_info': std_info,
    })

@login_required
def explain_plan(request):
    results = []
    with connection.cursor() as cursor:
        # С индексом — по статусу (индексированное поле)
        cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM loans_application WHERE status = 'Approved'")
        indexed = cursor.fetchall()

        # Без индекса — по purpose (неиндексированное поле)
        cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM loans_application WHERE purpose LIKE '%бизнес%'")
        not_indexed = cursor.fetchall()

    return render(request, 'loans/explain.html', {
        'indexed': indexed,
        'not_indexed': not_indexed,
    })