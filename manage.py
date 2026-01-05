#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
from django.db import connections, OperationalError

def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
    # try:
    #     from django.core.management import execute_from_command_line
    #
    #
    # except ImportError as exc:
    #     raise ImportError(
    #         "Couldn't import Django. Are you sure it's installed and "
    #         "available on your PYTHONPATH environment variable? Did you "
    #         "forget to activate a virtual environment?"
    #     ) from exc
    # execute_from_command_line(sys.argv)

    try:
        # Attempt to connect to the default PostgreSQL database
        connections['default'].cursor().execute('SELECT 1')  # Check the connection
        print('Connected to the PostgreSQL database')
    except OperationalError:
        # If connecting to the default database fails, print an error message
        print('Error: Unable to connect to the PostgreSQL database')
        # Switch to the backup SQLite database
        os.environ['DJANGO_SETTINGS_MODULE'] = 'core.settings_backup'
        print('Using the SQLite database')

    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
