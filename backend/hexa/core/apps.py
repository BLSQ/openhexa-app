from hexa.app import CoreAppConfig
from hexa.core.lookups import register_pattern_lookups


class CoreConfig(CoreAppConfig):
    name = "hexa.core"
    label = "core"

    ANONYMOUS_URLS = [
        "core:login",
        "core:ready",
        "core:jwks",
        "graphql",
    ]

    def ready(self):
        super().ready()
        register_pattern_lookups()
