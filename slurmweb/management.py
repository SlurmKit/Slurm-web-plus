# SPDX-License-Identifier: MIT

"""Translate named management actions into versioned Slurm REST requests."""

import re
from collections import namedtuple
from urllib.parse import quote


Action = namedtuple(
    "Action", "permission component endpoint prepare method invalidate query"
)
Action.__new__.__defaults__ = (False,)
NAME = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,127}\Z")


def fields(data, required=(), optional=()):
    if not isinstance(data, dict) or set(data) - set(required) - set(optional):
        raise ValueError("Unexpected management fields")
    if set(required) - set(data):
        raise ValueError("Missing required management fields")
    return data.copy()


def name(value):
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise ValueError("Enter a valid Slurm resource name")
    return value


def string(value, limit=512):
    if not isinstance(value, str) or len(value) > limit or "\x00" in value:
        raise ValueError("Invalid text field")
    return value.strip()


def number(value, minimum=0, maximum=4294967293):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("Enter an integer between %d and %d" % (minimum, maximum))
    return value


def optional_number(value):
    return {"set": True, "infinite": False, "number": number(value)}


def qos_upsert(_target, data):
    entry = fields(data, ("name", "priority"), ("description", "max_wall_minutes"))
    entry["name"] = name(entry["name"])
    entry["priority"] = optional_number(entry["priority"])
    if "description" in entry:
        entry["description"] = string(entry["description"])
    if "max_wall_minutes" in entry:
        minutes = entry.pop("max_wall_minutes")
        entry["limits"] = {
            "max": {"wall_clock": {"per": {"job": optional_number(minutes)}}}
        }
    return {"qos": [entry]}


def node_drain(_target, data):
    reason = string(fields(data, ("reason",))["reason"])
    if not reason:
        raise ValueError("Enter a reason for draining the node")
    return {"state": ["DRAIN"], "reason": reason}


def node_resume(_target, data):
    fields(data)
    return {"state": ["RESUME"]}


def empty(_target, data):
    fields(data)
    return None


def job_update(_target, data):
    entry = fields(
        data,
        optional=("partition", "qos", "time_limit", "nice", "site_factor", "priority"),
    )
    if not entry:
        raise ValueError("Choose at least one job setting to change")
    for key in ("partition", "qos"):
        if key in entry:
            entry[key] = name(entry[key])
    if "time_limit" in entry:
        entry["time_limit"] = optional_number(number(entry["time_limit"], 1))
    for key in ("nice", "site_factor"):
        if key in entry:
            entry[key] = number(entry[key], -2147483645, 2147483645)
    if "priority" in entry:
        entry["priority"] = optional_number(entry["priority"])
    if "priority" in entry and set(entry) & {"nice", "site_factor"}:
        raise ValueError("Set a fixed priority separately from Nice and Site")
    return entry


def job_submit(login, data):
    entry = fields(
        data,
        ("name", "current_working_directory", "script"),
        ("partition", "account", "qos", "time_limit", "cpus_per_task"),
    )
    script = entry.pop("script")
    if (
        not isinstance(script, str)
        or not script.startswith("#!")
        or len(script) > 131072
    ):
        raise ValueError("Provide a batch script starting with #! (up to 128 KiB)")
    entry["name"] = name(entry["name"])
    cwd = string(entry["current_working_directory"], 4096)
    if not cwd.startswith("/"):
        raise ValueError("Provide an absolute working directory on the cluster")
    entry["current_working_directory"] = cwd
    for key in ("partition", "account", "qos"):
        if key in entry:
            entry[key] = name(entry[key])
    if "time_limit" in entry:
        entry["time_limit"] = optional_number(number(entry["time_limit"], 1))
    if "cpus_per_task" in entry:
        entry["cpus_per_task"] = number(entry["cpus_per_task"], 1, 65533)
    entry["user_id"] = name(login)
    entry["environment"] = ["PATH=/usr/bin:/bin"]
    return {"script": script, "job": entry}


def reservation_create(_target, data):
    entry = fields(
        data, ("name", "start_time", "duration", "nodes"), ("users", "accounts")
    )
    entry["name"] = name(entry["name"])
    entry["start_time"] = optional_number(entry["start_time"])
    entry["duration"] = optional_number(number(entry["duration"], 1))
    entry["node_list"] = [string(entry.pop("nodes"))]
    if not entry["node_list"][0]:
        raise ValueError("Enter nodes for the reservation")
    for key in ("users", "accounts"):
        if key in entry:
            if not isinstance(entry[key], str):
                raise ValueError("Enter a comma-separated list of %s" % key)
            entry[key] = [name(value.strip()) for value in entry[key].split(",")]
    if not ("users" in entry or "accounts" in entry):
        raise ValueError("Enter an allowed user or account")
    return entry


def account_upsert(_target, data):
    entry = fields(data, ("name",), ("description", "organization"))
    entry["name"] = name(entry["name"])
    for key in ("description", "organization"):
        if key in entry:
            entry[key] = string(entry[key])
    return {"accounts": [entry]}


def user_upsert(_target, data):
    entry = fields(data, ("name",), ("account",))
    user = {"name": name(entry["name"])}
    if "account" in entry:
        user["default"] = {"account": name(entry["account"])}
    return {"users": [user]}


def partition_upsert(_target, data):
    entry = fields(data, ("name", "nodes"), ("tier",))
    nodes = string(entry["nodes"])
    if not nodes:
        raise ValueError("Enter nodes for the partition")
    result = {"name": name(entry["name"]), "nodes": {"configured": nodes}}
    if "tier" in entry:
        result["priority"] = {"tier": number(entry["tier"], 0, 65533)}
    return {"partitions": [result]}


def association_save(_target, data):
    entry = fields(
        data,
        ("account", "user"),
        ("partition", "default_qos", "priority", "max_jobs", "max_wall_minutes"),
    )
    assoc = {
        key: name(entry[key])
        for key in ("account", "user", "partition")
        if key in entry
    }
    if "default_qos" in entry:
        assoc["default"] = {"qos": name(entry["default_qos"])}
    if "priority" in entry:
        assoc["priority"] = optional_number(entry["priority"])
    jobs = {}
    if "max_jobs" in entry:
        jobs["active"] = optional_number(entry["max_jobs"])
    if "max_wall_minutes" in entry:
        jobs["per"] = {"wall_clock": optional_number(entry["max_wall_minutes"])}
    if jobs:
        assoc["max"] = {"jobs": jobs}
    return {"associations": [assoc]}


def node_update(_target, data):
    entry = fields(data, optional=("comment", "features"))
    if not entry:
        raise ValueError("Choose at least one node setting to change")
    if "comment" in entry:
        entry["comment"] = string(entry["comment"])
    if "features" in entry:
        features = string(entry["features"])
        entry["features"] = (
            [name(item.strip()) for item in features.split(",")] if features else []
        )
    return entry


def reservation_update(target, data):
    entry = fields(data, optional=("duration", "comment"))
    if not entry:
        raise ValueError("Choose at least one reservation setting to change")
    result = {"name": target}
    if "duration" in entry:
        result["duration"] = optional_number(number(entry["duration"], 1))
    if "comment" in entry:
        result["comment"] = string(entry["comment"])
    return result


def association_delete(target, data):
    fields(data)
    if not target.isdecimal() or int(target) <= 0:
        raise ValueError("Enter a valid association ID")
    return {"id": target}


def expand_hosts(_target, data):
    hostlist = string(fields(data, ("hostlist",))["hostlist"], 2048)
    if not hostlist or not re.fullmatch(r"[a-zA-Z0-9_.\[\],-]+", hostlist):
        raise ValueError("Enter a valid hostlist expression")
    return {"hostlist": hostlist}


def compress_hosts(_target, data):
    raw = string(fields(data, ("hostnames",))["hostnames"], 8192)
    return {"hostnames": [name(item) for item in re.split(r"[\s,]+", raw)]}


def requeue_jobs(_target, data):
    jobs = string(fields(data, ("jobs",))["jobs"], 2048).split(",")
    if not 1 <= len(jobs) <= 100 or any(
        not re.fullmatch(r"[1-9][0-9]{0,9}", job) for job in jobs
    ):
        raise ValueError("Select between 1 and 100 jobs")
    return {"jobs": list(dict.fromkeys(jobs))}


ACTIONS = {
    "jobs-requeue": Action(
        "jobs-manage", "slurm", "jobs/requeue", requeue_jobs, "POST", "jobs"
    ),
    "hostlist-expand": Action(
        "nodes-view", "util", "hostnames", expand_hosts, "POST", None
    ),
    "hostlist-compress": Action(
        "nodes-view", "util", "hostlist", compress_hosts, "POST", None
    ),
    "licenses-list": Action("nodes-view", "slurm", "licenses/", empty, "GET", None),
    "association-save": Action(
        "accounts-manage",
        "slurmdb",
        "associations/",
        association_save,
        "POST",
        "associations",
    ),
    "association-delete": Action(
        "accounts-manage",
        "slurmdb",
        "associations/",
        association_delete,
        "DELETE",
        "associations",
        True,
    ),
    "node-update": Action(
        "nodes-manage", "slurm", "node/{target}", node_update, "POST", "nodes"
    ),
    "reservation-update": Action(
        "reservations-manage",
        "slurm",
        "reservation",
        reservation_update,
        "POST",
        "reservations",
    ),
    "qos-save": Action("qos-manage", "slurmdb", "qos/", qos_upsert, "POST", "qos"),
    "qos-delete": Action(
        "qos-manage", "slurmdb", "qos/{target}", empty, "DELETE", "qos"
    ),
    "node-drain": Action(
        "nodes-manage", "slurm", "node/{target}", node_drain, "POST", "nodes"
    ),
    "node-resume": Action(
        "nodes-manage", "slurm", "node/{target}", node_resume, "POST", "nodes"
    ),
    "job-update": Action(
        "jobs-manage", "slurm", "job/{target}", job_update, "POST", "jobs"
    ),
    "job-requeue": Action(
        "jobs-manage", "slurm", "job/{target}/requeue", empty, "GET", "jobs"
    ),
    "job-submit": Action(
        "jobs-submit", "slurm", "job/submit", job_submit, "POST", "jobs"
    ),
    "reservation-create": Action(
        "reservations-manage",
        "slurm",
        "reservation",
        reservation_create,
        "POST",
        "reservations",
    ),
    "reservation-delete": Action(
        "reservations-manage",
        "slurm",
        "reservation/{target}",
        empty,
        "DELETE",
        "reservations",
    ),
    "account-save": Action(
        "accounts-manage", "slurmdb", "accounts/", account_upsert, "POST", "accounts"
    ),
    "account-delete": Action(
        "accounts-manage", "slurmdb", "account/{target}", empty, "DELETE", "accounts"
    ),
    "user-save": Action(
        "users-manage", "slurmdb", "users/", user_upsert, "POST", "associations"
    ),
    "user-delete": Action(
        "users-manage", "slurmdb", "user/{target}", empty, "DELETE", "associations"
    ),
    "partition-save": Action(
        "partitions-manage",
        "slurm",
        "partitions/",
        partition_upsert,
        "POST",
        "partitions",
    ),
    "partition-delete": Action(
        "partitions-manage",
        "slurm",
        "partition/{target}",
        empty,
        "DELETE",
        "partitions",
    ),
    "reconfigure": Action(
        "scheduler-manage", "slurm", "reconfigure/", empty, "GET", None
    ),
}


def build_request(operation, target, data, login):
    action = ACTIONS[operation]
    if "{target}" in action.endpoint:
        target = name(target)
        if operation.startswith("job-") and not target.isdecimal():
            raise ValueError("Enter a numeric job ID")
    elif operation in ("association-delete", "reservation-update"):
        target = name(target)
    elif target is not None:
        raise ValueError("Unexpected resource target")
    body = action.prepare(login if operation == "job-submit" else target, data)
    endpoint = action.endpoint.format(target=quote(target, safe="") if target else "")
    return action, endpoint, body


API_PATH = re.compile(
    r"/(slurm|slurmdb|util)/v(\d+\.\d+\.\d+)/([\w./{}-]+)\Z", re.ASCII
)
API_PARAM = re.compile(r"\{([\w-]+)\}")
API_METHODS = {"get", "post", "put", "patch", "delete", "head", "options"}


def _resolve(spec, obj):
    """Resolve local OpenAPI references without fetching external documents."""
    visited = set()
    while isinstance(obj, dict) and "$ref" in obj:
        ref = obj["$ref"]
        if not isinstance(ref, str) or not ref.startswith("#/") or ref in visited:
            return {}
        visited.add(ref)
        obj = spec
        for part in ref[2:].split("/"):
            obj = obj.get(part.replace("~1", "/").replace("~0", "~"), {})
            if not isinstance(obj, dict):
                return {}
    return obj if isinstance(obj, dict) else {}


def _schema_fields(spec, schema):
    required = set(schema.get("required", []))
    return [
        _field(spec, key, value, key in required)
        for key, value in schema.get("properties", {}).items()
        if not _resolve(spec, value).get("readOnly")
        and key not in ("errors", "warnings", "meta")
    ]


def _field(spec, key, value, required, description=""):
    value = _resolve(spec, value)
    value_type = value.get("type")
    if value_type == "array":
        options = _resolve(spec, value.get("items")).get("enum", [])
    else:
        options = value.get("enum", [])
    return {
        "name": key,
        "required": required,
        "type": value_type or "json",
        "description": description or value.get("description", ""),
        "enum": options,
    }


def discover_operations(spec, include_fields=False):
    for path, item in spec.get("paths", {}).items():
        if not API_PATH.fullmatch(path) or any(
            part in (".", "..", "") for part in path.strip("/").split("/")
        ):
            continue
        item = _resolve(spec, item)
        for method, operation in item.items():
            if method not in API_METHODS:
                continue
            operation = _resolve(spec, operation)
            entry = {
                "path": path,
                "method": method.upper(),
                "summary": operation.get("summary", ""),
            }
            if include_fields:
                parameters = {}
                for param in item.get("parameters", []) + operation.get(
                    "parameters", []
                ):
                    param = _resolve(spec, param)
                    if param.get("in") in ("path", "query") and param.get("name"):
                        parameters[param["in"], param["name"]] = _field(
                            spec,
                            param["name"],
                            param.get("schema"),
                            param["in"] == "path" or param.get("required", False),
                            param.get("description", ""),
                        )
                entry["parameters"] = [
                    dict(field, location=location)
                    for (location, _), field in parameters.items()
                ]
                body = _resolve(spec, operation.get("requestBody"))
                json_content = body.get("content", {}).get("application/json", {})
                schema = _resolve(spec, json_content.get("schema"))
                entry["body"] = (
                    {
                        "required": body.get("required", False),
                        "fields": _schema_fields(spec, schema),
                    }
                    if "application/json" in body.get("content", {})
                    else None
                )
            yield entry


def advanced_request(data, spec):
    payload = fields(data, ("path", "method"), ("params", "query", "body"))
    path, method = payload["path"], payload["method"]
    if (
        not isinstance(path, str)
        or not isinstance(method, str)
        or not any(
            (path, method) == (operation["path"], operation["method"])
            for operation in discover_operations(spec)
        )
    ):
        raise ValueError("Choose an operation advertised by the Slurm REST service")
    component, version, endpoint = API_PATH.fullmatch(path).groups()
    params = fields(payload.get("params", {}), API_PARAM.findall(endpoint))

    def replace(match):
        raw = params[match.group(1)]
        if (
            not isinstance(raw, str)
            or not raw
            or len(raw) > 256
            or raw in (".", "..")
            or not re.fullmatch(r"[\w.,+@:\[\]-]+", raw, re.ASCII)
        ):
            raise ValueError("Invalid URL parameter")
        return quote(raw, safe="")

    endpoint = API_PARAM.sub(replace, endpoint)
    if "{" in endpoint or "}" in endpoint:
        raise ValueError("Unsupported Slurm URL parameter")
    query = payload.get("query", {})
    if not isinstance(query, dict):
        raise ValueError("Query parameters must be a JSON object")

    # Slurm models arrays as lists in OpenAPI and accepts comma separated values
    # for list query arguments. JSON scalar booleans must remain lowercase.
    def query_string(value):
        if isinstance(value, bool):
            return str(value).lower()
        if isinstance(value, (str, int, float)):
            return str(value)
        raise ValueError("Query values must be scalars or lists of scalars")

    query = {
        key: ",".join(map(query_string, value))
        if isinstance(value, list)
        else query_string(value)
        for key, value in query.items()
        if value is not None
    }
    if method in ("GET", "HEAD", "OPTIONS") and "body" in payload:
        raise ValueError("This HTTP method does not accept a JSON request body")
    return component, version, endpoint, method, query, payload.get("body")
