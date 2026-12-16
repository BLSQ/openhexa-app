"""Pattern lookups that work on email columns with the ``case_insensitive`` collation.

On databases migrated before core/0009 was emptied (production), that collation is
nondeterministic and PostgreSQL refuses LIKE on it, which breaks ``contains``-style
lookups such as the Django admin search. These lookups match such columns through
the deterministic ``und-x-icu`` collation instead; other columns are unaffected.
"""

from django.db.models import EmailField
from django.db.models.functions import Collate
from django.db.models.lookups import (
    Contains,
    EndsWith,
    IContains,
    IEndsWith,
    IStartsWith,
    StartsWith,
)

CASE_INSENSITIVE_COLLATION = "case_insensitive"
PATTERN_COLLATION = "und-x-icu"


class PatternCollationMixin:
    def process_lhs(self, compiler, connection, lhs=None):
        lhs = lhs or self.lhs
        if (
            getattr(lhs.output_field, "db_collation", None)
            == CASE_INSENSITIVE_COLLATION
        ):
            lhs = Collate(lhs, PATTERN_COLLATION)
        return super().process_lhs(compiler, connection, lhs)


def register_pattern_lookups():
    for lookup in (Contains, IContains, StartsWith, IStartsWith, EndsWith, IEndsWith):
        EmailField.register_lookup(
            type(lookup.__name__, (PatternCollationMixin, lookup), {})
        )
