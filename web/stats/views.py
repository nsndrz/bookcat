from django.views.generic import TemplateView

from .services import build_panels


class Overview(TemplateView):
    template_name = "stats/overview.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["panels"] = build_panels()
        return context