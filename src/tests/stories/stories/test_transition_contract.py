import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from stories.stories import services
from tests.utils import factories as f

RULES = Path(__file__).resolve().parents[4] / "docs/agent/api/contracts.yaml"
STORY = yaml.safe_load(RULES.read_text())["story"]
pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("case,expected", STORY["cases"].items())
async def test_transition_contract(client, project_template, case, expected):
    project = await f.create_project(project_template)
    workflow = await project.workflows.afirst()
    initial = await workflow.statuses.afirst()
    target = await workflow.statuses.alast()
    story = await f.create_story(project=project, workflow=workflow, status=initial)
    actor = project.created_by
    await story.arefresh_from_db()
    previous = (story.status_id, story.workflow_id, story.version, story.order, story.title, story.description)
    data = {"version": story.version, "statusId": target.b64id}
    destination = workflow
    if case == "change_workflow":
        destination = await f.create_workflow(project=project, statuses=2)
        target = await destination.statuses.afirst()
        data = {"version": story.version, "workflowId": destination.b64id}
    elif case == "valid_both":
        data["workflowId"] = workflow.b64id
    elif case == "same_workflow":
        data = {"version": story.version, "workflowId": workflow.b64id}
    elif case == "same_status":
        data["statusId"] = initial.b64id
    elif case == "foreign_status":
        other = await f.create_workflow(project=project, statuses=2)
        data["statusId"] = (await other.statuses.afirst()).b64id
    elif case == "foreign_workflow":
        other_project = await f.create_project(project_template)
        foreign = await other_project.workflows.afirst()
        data = {"version": story.version, "workflowId": foreign.b64id}
    elif case in {"stale_title", "stale_status", "stale_description"}:
        await type(story).objects.filter(pk=story.pk).aupdate(version=story.version + 1)
        await story.arefresh_from_db()
        previous = (story.status_id, story.workflow_id, story.version, story.order, story.title, story.description)
        if case == "stale_title":
            data["title"] = "must not be persisted"
        elif case == "stale_description":
            data["description"] = "must not be persisted"
    elif case == "forbidden":
        actor = await f.create_user()

    if case == "move":
        await f.create_story(project=project, workflow=workflow, status=target, order=350)
    client.login(actor)
    with (
        patch.object(services.stories_events, "emit_event_when_story_is_updated") as event,
        patch.object(services.stories_notifications, "notify_when_story_status_change") as status_notice,
        patch.object(services.stories_notifications, "notify_when_story_workflow_change") as flow_notice,
    ):
        url = STORY["endpoint"].format(project=project.b64id, ref=story.ref)
        response = await client.patch(url, json=data)
        await story.arefresh_from_db()
        if directory := os.getenv("TENZU_STORY_SNAPSHOTS"):
            payload = response.data.get("data", {})
            error = response.data.get("error", {})
            observed = {
                "http_status": response.status_code,
                "response_keys": sorted(payload),
                "error_code": error.get("code"),
                "error_detail": error.get("detail"),
                "version_delta": story.version - previous[2],
                "changed_workflow": story.workflow_id != previous[1],
                "changed_status": story.status_id != previous[0],
                "title_preserved": story.title == previous[4],
                "description_preserved": story.description == previous[5],
                "event_calls": event.await_count,
                "status_notices": status_notice.await_count,
                "workflow_notices": flow_notice.await_count,
            }
            # Factory orders differ across test processes. Record the final order.
            observed["final_order"] = story.order if expected == 200 else None
            (Path(directory) / (case + ".json")).write_text(
                json.dumps(observed, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        assert response.status_code == expected, response.data
        if expected != 200:
            if expected == 400:
                detail = {
                    "same_workflow": "updating-story-with-wrong-version-error",
                    "stale_description": "updating-story-with-wrong-version-error",
                    "same_status": "updating-story-with-wrong-version-error",
                    "stale_title": "updating-story-with-wrong-version-error",
                    "foreign_status": "invalid-status-error",
                    "foreign_workflow": "invalid-workflow-error",
                }
                assert response.data["error"]["detail"] == detail[case]
            assert (story.status_id, story.workflow_id, story.version, story.order, story.title, story.description) == previous
            event.assert_not_awaited()
            status_notice.assert_not_awaited()
            flow_notice.assert_not_awaited()
            return
        assert (story.status_id, story.workflow_id) == (target.id, destination.id)
        assert story.version == previous[2] + 1 == response.data["data"]["version"]
        assert response.data["data"]["ref"] == story.ref
        assert story.order == (450 if case == "move" else 100)
        event.assert_awaited_once()
        assert set(event.await_args.kwargs["updates_attrs"]) == (
            {"workflow", "status", "order"} if case == "change_workflow" else {"status", "order"}
        )
        assert status_notice.await_count == int(case != "change_workflow")
        assert flow_notice.await_count == int(case == "change_workflow")


async def test_no_target_status(project_template):
    project = await f.create_project(project_template)
    workflow = await project.workflows.afirst()
    initial = await workflow.statuses.afirst()
    story = await f.create_story(project=project, workflow=workflow, status=initial)
    empty = await f.create_workflow(project=project, statuses=0)
    assert not await empty.statuses.aexists()
    with pytest.raises(services.ex.WorkflowHasNotStatusesError):
        await services.update_story(story, story.version, project.created_by, {"workflow_id": empty.id})
    await story.arefresh_from_db()
    assert (story.status_id, story.workflow_id) == (initial.id, workflow.id)
