import os
from django.core.wsgi import get_wsgi_application
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "hane_pharmacy.settings")
application = get_wsgi_application()
