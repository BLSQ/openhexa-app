from __future__ import annotations

import base64

from hexa.core.credentials import HexaCredentials
from hexa.plugins.connector_airflow.models import DAG


class PipelinesCredentials(HexaCredentials):
    """The credentials an Airflow DAG gets from ``pipelines:credentials``, filled by each connector."""

    def __init__(self, dag: DAG):
        self.dag = dag
        self.env: dict[str, str] = {}
        self.files: dict[str, bytes] = {}

    @property
    def reference_id(self):
        return self.dag.id

    def update_env(self, env_dict):
        self.env.update(**env_dict)

    def to_dict(self):
        return {
            "env": self.env,
            "files": {k: base64.b64encode(v).decode() for k, v in self.files.items()},
        }
