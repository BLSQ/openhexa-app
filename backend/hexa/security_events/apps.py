from hexa.app import CoreAppConfig


class SecurityEventsConfig(CoreAppConfig):
    name = "hexa.security_events"
    label = "security_events"

    def ready(self):
        super().ready()
        from . import signals  # noqa: F401 (connects the receivers)
