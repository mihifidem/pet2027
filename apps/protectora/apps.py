from django.apps import AppConfig


class ProtectoraConfig(AppConfig):
      default_auto_field = "django.db.models.BigAutoField"
      name = "apps.protectora"

      def ready(self):
            from . import signals
    
