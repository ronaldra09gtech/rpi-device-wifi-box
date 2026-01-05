from django.core.management.base import BaseCommand
from dashboard.models import DeviceConfig, RatePlan


class Command(BaseCommand):
    help = 'Seed initial data for Piso WiFi dashboard'

    def handle(self, *args, **options):
        # Create or update device config
        config, created = DeviceConfig.objects.get_or_create(pk=1)
        if created:
            self.stdout.write(self.style.SUCCESS('Created default device configuration'))
        else:
            self.stdout.write('Device configuration already exists')

        # Create default rate plans
        rate_plans = [
            {
                'name': '5 Pesos',
                'description': '30 minutes of WiFi access',
                'price_peso': 5.00,
                'plan_type': 'time',
                'duration_minutes': 30,
                'is_default': True,
            },
            {
                'name': '10 Pesos',
                'description': '1 hour of WiFi access',
                'price_peso': 10.00,
                'plan_type': 'time',
                'duration_minutes': 60,
            },
            {
                'name': '20 Pesos',
                'description': '2 hours of WiFi access',
                'price_peso': 20.00,
                'plan_type': 'time',
                'duration_minutes': 120,
            },
            {
                'name': '50 Pesos',
                'description': '5 hours of WiFi access',
                'price_peso': 50.00,
                'plan_type': 'time',
                'duration_minutes': 300,
            },
            {
                'name': '100 Pesos',
                'description': '1 day unlimited access',
                'price_peso': 100.00,
                'plan_type': 'unlimited',
                'duration_minutes': 1440,  # 24 hours
            },
            {
                'name': '1GB Data',
                'description': '1GB data package',
                'price_peso': 15.00,
                'plan_type': 'data',
                'data_limit_mb': 1024,
            },
            {
                'name': '5GB Data',
                'description': '5GB data package',
                'price_peso': 50.00,
                'plan_type': 'data',
                'data_limit_mb': 5120,
            },
        ]

        for plan_data in rate_plans:
            plan, created = RatePlan.objects.get_or_create(
                name=plan_data['name'],
                defaults=plan_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created rate plan: {plan.name}'))
            else:
                self.stdout.write(f'Rate plan already exists: {plan.name}')

        self.stdout.write(self.style.SUCCESS('Seed data complete!'))
