"""Create and enable the ai_decision_strategy multivariate flag via the Flagsmith Admin API.

Usage:
    set FLAGSMITH_API_TOKEN=<admin token>        (PowerShell: $env:FLAGSMITH_API_TOKEN="...")
    python scripts/create_flagsmith_flag.py

The script reads FLAGSMITH_ENVIRONMENT_KEY from backend/.env, finds the environment
that key belongs to, then creates the feature with three variations and enables it.

A server-side environment key cannot do this: it is read-only flag evaluation.
The Admin API requires a separate organisation-level API token.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

API_BASE = os.getenv("FLAGSMITH_ADMIN_API_URL", "https://api.flagsmith.com/api/v1").rstrip("/")
FEATURE_NAME = "ai_decision_strategy"
VARIATIONS = ("rule_based", "predictive_ai", "multi_agent")


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    token = os.getenv("FLAGSMITH_API_TOKEN")
    environment_key = os.getenv("FLAGSMITH_ENVIRONMENT_KEY")

    if not token:
        fail(
            "FLAGSMITH_API_TOKEN is not set. Create an organisation API token in "
            "Flagsmith (Organisation Settings -> API Keys) and export it first."
        )
    if not environment_key:
        fail("FLAGSMITH_ENVIRONMENT_KEY is not set in backend/.env")

    headers = {"Authorization": f"Api-Key {token}"}

    with httpx.Client(base_url=API_BASE, headers=headers, timeout=30.0) as client:
        projects = client.get("/projects/")
        if projects.status_code == 401:
            fail("Admin API rejected the token (401). Check FLAGSMITH_API_TOKEN.")
        projects.raise_for_status()

        match = None
        for project in projects.json().get("results", []):
            detail = client.get(f"/projects/{project['id']}/")
            detail.raise_for_status()
            for environment in detail.json().get("environments", []):
                if environment.get("api_key") == environment_key:
                    match = (project, environment)
                    break
            if match:
                break

        if not match:
            fail(
                "No environment in this organisation matches FLAGSMITH_ENVIRONMENT_KEY. "
                "The key belongs to a different project or organisation."
            )

        project, environment = match
        project_id = project["id"]
        environment_id = environment["id"]
        print(f"project:     {project['name']} ({project_id})")
        print(f"environment: {environment['name']} ({environment_id})")

        existing = client.get(f"/projects/{project_id}/features/")
        existing.raise_for_status()
        feature = next(
            (item for item in existing.json().get("results", []) if item["name"] == FEATURE_NAME),
            None,
        )

        if feature:
            print(f"feature:     {FEATURE_NAME} already exists ({feature['id']})")
        else:
            created = client.post(
                f"/projects/{project_id}/features/",
                json={
                    "name": FEATURE_NAME,
                    "type": "MULTIVARIATE",
                    "initial_value": VARIATIONS[0],
                    "default_enabled": True,
                    "description": "Selects the supply-chain decision strategy per shipment.",
                },
            )
            if created.status_code >= 400:
                fail(f"could not create feature: {created.status_code} {created.text[:300]}")
            feature = created.json()
            print(f"feature:     created {FEATURE_NAME} ({feature['id']})")

        feature_id = feature["id"]

        options = client.get(f"/projects/{project_id}/features/{feature_id}/mv-options/")
        options.raise_for_status()
        present = {item.get("string_value") for item in options.json().get("results", [])}

        share = round(100 / len(VARIATIONS), 2)
        for value in VARIATIONS:
            if value in present:
                print(f"variation:   {value} already present")
                continue
            added = client.post(
                f"/projects/{project_id}/features/{feature_id}/mv-options/",
                json={
                    "type": "unicode",
                    "string_value": value,
                    "default_percentage_allocation": share,
                },
            )
            if added.status_code >= 400:
                fail(f"could not add variation {value}: {added.status_code} {added.text[:300]}")
            print(f"variation:   added {value} ({share}%)")

        state = client.patch(
            f"/projects/{project_id}/features/{feature_id}/featurestates/{environment_id}/",
            json={"enabled": True},
        )
        if state.status_code >= 400:
            fail(f"could not enable feature: {state.status_code} {state.text[:300]}")
        print(f"state:       enabled in {environment['name']}")

    print("\nDone. Re-run POST /api/flags/strategy; no backend restart is needed.")


if __name__ == "__main__":
    main()
