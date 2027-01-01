from django.conf import settings


def version(request):
    """Версия сборки в шаблонах."""
    return {"app_version": settings.APP_VERSION}