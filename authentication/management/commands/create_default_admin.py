"""
Management command to create the default admin user for PisoWiFi.

Usage:
    python manage.py create_default_admin

This command creates the default admin user if it doesn't exist:
    Username: pisoadmin
    Password: admin123456789

Run this command during initial deployment or setup.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Create the default PisoWiFi admin user'

    # Default credentials
    DEFAULT_USERNAME = 'pisoadmin'
    DEFAULT_PASSWORD = 'admin123456789'
    DEFAULT_EMAIL = 'admin@pisowifi.local'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Reset password even if user already exists',
        )

    def handle(self, *args, **options):
        User = get_user_model()
        force = options.get('force', False)

        user, created = User.objects.get_or_create(
            username=self.DEFAULT_USERNAME,
            defaults={
                'email': self.DEFAULT_EMAIL,
                'is_staff': True,
                'is_superuser': True,
            }
        )

        if created:
            user.set_password(self.DEFAULT_PASSWORD)
            user.save()
            self.stdout.write(
                self.style.SUCCESS(
                    f'Default admin user created successfully!\n'
                    f'  Username: {self.DEFAULT_USERNAME}\n'
                    f'  Password: {self.DEFAULT_PASSWORD}\n'
                    f'  Please change the password after first login.'
                )
            )
        elif force:
            user.set_password(self.DEFAULT_PASSWORD)
            user.is_staff = True
            user.is_superuser = True
            user.save()
            self.stdout.write(
                self.style.SUCCESS(
                    f'Admin user password reset successfully!\n'
                    f'  Username: {self.DEFAULT_USERNAME}\n'
                    f'  Password: {self.DEFAULT_PASSWORD}'
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    f'Admin user "{self.DEFAULT_USERNAME}" already exists. '
                    f'Use --force to reset the password.'
                )
            )
