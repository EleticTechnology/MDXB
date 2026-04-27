"""
Seed demo data — useful for local testing.

Run:  python manage.py seed_demo
Creates a financial-officer user + 3 sample members in different states.
"""
from datetime import date

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from members.models import User, Member


class Command(BaseCommand):
    help = 'Seed demo users and sample members'

    def handle(self, *args, **opts):
        # Financial officer group
        fo, _ = Group.objects.get_or_create(name='Financial Officers')
        fo.permissions.set(Permission.objects.filter(
            content_type__app_label='payments',
        ))
        self.stdout.write('✔ Financial Officers group ensured')

        # Demo officer
        if not User.objects.filter(email='finance@example.com').exists():
            u = User.objects.create_user('finance@example.com', 'demo-pass-1234',
                                         is_staff=True)
            u.groups.add(fo)
            self.stdout.write('✔ finance@example.com / demo-pass-1234 (staff)')

        # Demo members
        samples = [
            ('ali@example.com', 'علي محمد', date(1990, 5, 12),
             'AB1234567', '784-1990-1234567-1', Member.Status.PENDING),
            ('sara@example.com', 'سارة أحمد', date(1985, 11, 3),
             'CD7654321', '784-1985-7654321-2', Member.Status.APPROVED),
            ('omar@example.com', 'عمر السوداني', date(1978, 1, 20),
             'EF9988776', '784-1978-9988776-3', Member.Status.REJECTED),
        ]
        for email, name, dob, pp, eid, st in samples:
            if User.objects.filter(email=email).exists():
                continue
            u = User.objects.create_user(email, 'demo-pass-1234')
            m = Member.objects.create(
                user=u, full_name_ar=name, date_of_birth=dob,
                address='دبي - الإمارات', occupation='موظف',
                phone='+971501234567',
                passport_number=pp, emirates_id=eid,
                status=st,
            )
            if st == Member.Status.APPROVED:
                m.membership_number = Member.generate_membership_number(
                    dob.year)
                m.save()
            self.stdout.write(f'✔ {name} → {st}')

        self.stdout.write(self.style.SUCCESS('Done.'))
