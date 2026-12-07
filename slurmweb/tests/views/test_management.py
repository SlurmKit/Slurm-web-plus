# SPDX-License-Identifier: MIT

from unittest import mock

from slurmweb.management import ACTIONS
from slurmweb.version import get_version
from ..lib.agent import ModifyActionsInPolicy, TestAgentBase


class TestManagementViews(TestAgentBase):
    def setUp(self):
        self.setup_client()
        self.url = f"/v{get_version()}"
        self.app.slurmrestd.manage = mock.Mock(return_value={})

    def test_qos_update_requires_permission_and_valid_fields(self):
        url = f"{self.url}/management/qos-save"
        body = {"fields": {"name": "delivery", "priority": 25, "max_wall_minutes": 60}}
        assert self.client.post(url, json=body).status_code == 403
        with ModifyActionsInPolicy(self.app.policy, "user", add="qos-manage"):
            assert self.client.post(url, json=body).status_code == 200
            self.app.slurmrestd.manage.assert_called_once_with(
                ACTIONS["qos-save"],
                "qos/",
                {
                    "qos": [
                        {
                            "name": "delivery",
                            "priority": {"set": True, "infinite": False, "number": 25},
                            "limits": {
                                "max": {
                                    "wall_clock": {
                                        "per": {
                                            "job": {
                                                "set": True,
                                                "infinite": False,
                                                "number": 60,
                                            }
                                        }
                                    }
                                }
                            },
                        }
                    ]
                },
                None,
            )
            body["fields"]["priority"] = True
            assert self.client.post(url, json=body).status_code == 400

    def test_job_submission_uses_authenticated_login(self):
        url = f"{self.url}/management/job-submit"
        body = {
            "fields": {
                "name": "job",
                "script": "#!/bin/sh\ntrue",
                "current_working_directory": "/tmp",
            }
        }
        with ModifyActionsInPolicy(self.app.policy, "user", add="jobs-submit"):
            assert self.client.post(url, json=body).status_code == 200
            job = self.app.slurmrestd.manage.call_args.args[2]["job"]
            assert job["user_id"] == self.user.login
            assert job["environment"] == ["PATH=/usr/bin:/bin"]
            body["fields"]["user_id"] = "root"
            assert self.client.post(url, json=body).status_code == 400

    def test_advanced_only_executes_advertised_operations(self):
        path = "/slurm/v0.0.45/job/{job_id}"
        self.app.slurmrestd.management_openapi = mock.Mock(
            return_value={"paths": {path: {"delete": {"summary": "Cancel job"}}}}
        )
        execute = self.app.slurmrestd.management_advanced = mock.Mock(
            return_value={"status": 200, "data": {}}
        )
        url = f"{self.url}/management-request"
        body = {"path": path, "method": "DELETE", "params": {"job_id": "42"}}
        assert self.client.post(url, json=body).status_code == 403
        with ModifyActionsInPolicy(self.app.policy, "user", add="slurm-api-manage"):
            assert self.client.get(f"{self.url}/management-operations").json == [
                {
                    "path": path,
                    "method": "DELETE",
                    "summary": "Cancel job",
                    "parameters": [],
                    "body": None,
                }
            ]
            assert self.client.post(url, json=body).status_code == 200
            execute.assert_called_once_with(
                "slurm", "0.0.45", "job/42", "DELETE", {}, None
            )
            body["params"]["job_id"] = "../nodes"
            assert self.client.post(url, json=body).status_code == 400
            body["params"]["job_id"] = "42"
            body["method"] = "POST"
            assert self.client.post(url, json=body).status_code == 400

    def test_batch_requeue_reports_individual_failures(self):
        self.app.slurmrestd.manage.return_value = {
            "status": [
                [{"job_id": 42, "error_code": 0}, {"job_id": 43, "error_code": 1}]
            ]
        }
        url = f"{self.url}/management/jobs-requeue"
        payload = {"fields": {"jobs": "42,43"}}
        assert self.client.post(url, json=payload).status_code == 403
        with ModifyActionsInPolicy(self.app.policy, "user", add="jobs-manage"):
            assert self.client.post(url, json=payload).json["failed_jobs"] == ["43"]


def test_openapi_catalog_covers_all_versioned_operations():
    import json
    from pathlib import Path

    from slurmweb.management import advanced_request, discover_operations

    fixtures = Path(__file__).resolve().parents[3] / "tests/assets/slurmrestd"
    for fixture in sorted(fixtures.glob("*/openapi-v3.json")):
        spec = json.loads(fixture.read_text())
        expected = {
            (path, method.upper())
            for path, item in spec["paths"].items()
            for method in item
            if method in {"get", "post", "put", "patch", "delete", "head", "options"}
        }
        operations = list(discover_operations(spec, include_fields=True))
        assert {(item["path"], item["method"]) for item in operations} == expected
        for operation in operations:
            params = {
                field["name"]: "42"
                for field in operation["parameters"]
                if field["location"] == "path"
            }
            payload = {
                "path": operation["path"],
                "method": operation["method"],
                "params": params,
            }
            component, version, endpoint, method, _, _ = advanced_request(payload, spec)
            assert "{" not in endpoint
            assert f"/{component}/v{version}/" in operation["path"]
            assert method == operation["method"]


def test_job_priority_adjustments():
    from slurmweb.management import build_request

    _, _, payload = build_request(
        "job-update", "42", {"nice": -100, "site_factor": 50}, "test"
    )
    assert payload == {"nice": -100, "site_factor": 50}
    _, _, payload = build_request("job-update", "42", {"priority": 1200}, "test")
    assert payload == {"priority": {"set": True, "infinite": False, "number": 1200}}


def test_association_management_uses_typed_fields_and_exact_delete_selector():
    from slurmweb.management import build_request
    from slurmweb.slurmrestd import Slurmrestd

    action, endpoint, body = build_request(
        "association-save",
        None,
        {"account": "research", "user": "alice", "max_jobs": 2},
        "admin",
    )
    assert (action.permission, action.component, endpoint) == (
        "accounts-manage",
        "slurmdb",
        "associations/",
    )
    assert body == {
        "associations": [
            {
                "account": "research",
                "user": "alice",
                "max": {
                    "jobs": {"active": {"set": True, "infinite": False, "number": 2}}
                },
            }
        ]
    }
    action, endpoint, query = build_request("association-delete", "42", {}, "admin")
    backend = mock.Mock(api_version="0.0.45")
    Slurmrestd.manage(backend, action, endpoint, query, "42")
    backend._execute_request.assert_called_once_with(
        "slurmdb", "0.0.45", "associations/", method="DELETE", params={"id": "42"}
    )


def test_resource_operations_generate_slurm_payloads():
    from slurmweb.management import build_request

    cases = [
        ("node-update", "node01", {"features": "a,b"}, {"features": ["a", "b"]}),
        (
            "reservation-update",
            "demo",
            {"comment": "test"},
            {"name": "demo", "comment": "test"},
        ),
        ("jobs-requeue", None, {"jobs": "42,43,42"}, {"jobs": ["42", "43"]}),
        (
            "hostlist-compress",
            None,
            {"hostnames": "node01\nnode02"},
            {"hostnames": ["node01", "node02"]},
        ),
    ]
    for operation, target, data, expected in cases:
        assert build_request(operation, target, data, "admin")[2] == expected
