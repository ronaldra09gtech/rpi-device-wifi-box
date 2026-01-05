import logging
from django.db import connections, DEFAULT_DB_ALIAS, OperationalError, transaction

logger = logging.getLogger(__name__)

class DatabaseFallbackMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.db = self

        try:
            # Try accessing the default database to check its availability
            connections[DEFAULT_DB_ALIAS].cursor().execute('SELECT 1')
            request.db_alias = DEFAULT_DB_ALIAS
            logger.info(f"Connected to the default database.")
        except OperationalError as e:
            # If the default database is not reachable, switch to the backup database
            request.db_alias = 'backup'
            logger.warning(f"Default database connection error: {e}. Switching to the backup database.")

        response = self.get_response(request)
        return response

    def __getattr__(self, name):
        # Redirect all database-related operations to the actual database connection
        try:
            # Try accessing the default database each time a database operation is requested
            connections[DEFAULT_DB_ALIAS].cursor().execute('SELECT 1')
            self.db_alias = DEFAULT_DB_ALIAS
            logger.info("Connected to the default database.")
        except OperationalError as e:
            # If the default database is not reachable, switch to the backup database for this request
            self.db_alias = 'backup'
            logger.warning(f"Default database connection error: {e}. Switching to the backup database for this request.")

        # Use the actual database connection for the requested operation
        return getattr(connections[self.db_alias], name)

    def on_commit(self, func):
        """
        Run the function on commit. If already committed, run it immediately.
        """
        if transaction.is_dirty():
            transaction.on_commit(func)
        else:
            func()
