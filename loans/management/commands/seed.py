from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from loans.models import Profile, CreditProduct, Application, TransactionLog
from datetime import date
import random

class Command(BaseCommand):
    help = 'Seed fake data'

    def handle(self, *args, **kwargs):
        # Продукты
        products_data = [
            ('Микрозайм до зарплаты', 'microloan', 150000, 3.5, 3),
            ('Потребительский кредит', 'credit', 3000000, 18.9, 36),
            ('Финансирование бизнеса', 'business', 50000000, 14.5, 60),
            ('Рефинансирование', 'refinance', 10000000, 12.0, 48),
            ('Ипотека', 'mortgage', 100000000, 10.5, 240),
            ('Автокредит', 'auto', 20000000, 15.5, 60),
        ]
        products = []
        for name, ptype, max_amt, rate, term in products_data:
            p, _ = CreditProduct.objects.get_or_create(
                name=name,
                defaults={
                    'product_type': ptype,
                    'max_amount': max_amt,
                    'interest_rate': rate,
                    'max_term_months': term,
                }
            )
            products.append(p)

        # Клиенты
        clients_data = [
            ('aibek_k', 'Айбек Қасымов', '1990-05-14', '900514300123'),
            ('dana_m', 'Дана Мұхамедова', '1995-08-22', '950822450234'),
            ('ruslan_t', 'Руслан Тоқтаров', '1988-03-10', '880310200345'),
            ('ainur_s', 'Айнұр Сейткали', '2000-11-30', '001130400456'),
            ('marat_b', 'Марат Бейсенов', '1975-07-19', '750719100567'),
        ]
        users = []
        for username, full_name, bd, iin in clients_data:
            if not User.objects.filter(username=username).exists():
                u = User.objects.create_user(username=username, password='test1234')
                Profile.objects.create(
                    user=u,
                    full_name=full_name,
                    birth_date=bd,
                    iin=iin
                )
                users.append(u)
            else:
                users.append(User.objects.get(username=username))

        # Заявки
        statuses = ['Pending', 'Approved', 'Rejected']
        purposes = [
            'Покупка бытовой техники',
            'Ремонт квартиры',
            'Открытие бизнеса',
            'Рефинансирование долга',
            'Покупка автомобиля',
            'Медицинские расходы',
        ]
        for i in range(15):
            user = random.choice(users)
            product = random.choice(products)
            amount = random.randint(50000, int(product.max_amount * 0.5))
            status = random.choice(statuses)
            try:
                full_name = user.profile.full_name
            except Exception:
                full_name = user.username
            app = Application.objects.create(
                user=user,
                client_name=full_name,
                client_email=f'{user.username}@mail.kz',
                product=product,
                amount=amount,
                term_months=random.randint(3, product.max_term_months),
                purpose=random.choice(purposes),
                status=status,
            )
            TransactionLog.objects.create(
                application=app,
                action=f'Заявка создана пользователем {user.username}'
            )
            if status != 'Pending':
                action = 'Одобрено менеджером' if status == 'Approved' else 'Отклонено менеджером'
                TransactionLog.objects.create(application=app, action=action)

        self.stdout.write(self.style.SUCCESS('Данные успешно добавлены!'))