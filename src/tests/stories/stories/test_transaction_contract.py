from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from asgiref.sync import async_to_sync
from django.db import connection, connections, transaction
import pytest

from stories.stories import repositories, services
from tests.utils import factories

pytestmark = pytest.mark.django_db(transaction=True)


async def seed(project_template):
    project = await factories.create_project(project_template)
    workflow = await project.workflows.afirst()
    first = await workflow.statuses.afirst()
    target = await workflow.statuses.alast()
    story = await factories.create_story(project=project, workflow=workflow, status=first)
    return story, target, project.created_by


@pytest.mark.parametrize("protected", [True, False], ids=["title", "status"])
def test_same_version_in_two_transactions(project_template, protected):
    story, target, _ = async_to_sync(seed)(project_template)
    initial_version = story.version
    ready = Barrier(2, timeout=10)
    values = (
        [{"title": "writer-a"}, {"title": "writer-b"}]
        if protected else [{"status_id": target.pk}, {"status_id": story.status_id}]
    )

    def write(fields):
        try:
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute("SET LOCAL lock_timeout = '10s'")
                    cursor.execute("SELECT pg_backend_pid(), current_setting('transaction_isolation')")
                    pid, isolation = cursor.fetchone()
                observed = type(story).objects.values_list("version", flat=True).get(pk=story.pk)
                ready.wait()
                updated = async_to_sync(repositories.update_story)(
                    id=story.pk, current_version=observed, values=fields
                )
            return pid, isolation, observed, updated
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(write, values))

    assert len({row[0] for row in results}) == 2
    assert {row[1] for row in results} == {"read committed"}
    assert {row[2] for row in results} == {initial_version}
    story.refresh_from_db()
    if protected:
        assert sorted(row[3] for row in results) == [False, True]
        winner = next(fields for fields, result in zip(values, results) if result[3])
        assert story.title == winner["title"]
        assert story.version == initial_version + 1
    else:
        assert all(row[3] for row in results)
        assert story.status_id in {fields["status_id"] for fields in values}
        assert story.version == initial_version + 2


@pytest.mark.parametrize("failure", ["write", "event", "notification"])
async def test_failure_boundary(project_template, failure):
    story, target, actor = await seed(project_template)
    before = (story.status_id, story.version, story.order)
    marker = RuntimeError("coursework controlled failure")
    original_update = repositories.update_story

    async def update(**kwargs):
        if failure == "write":
            raise marker
        return await original_update(**kwargs)

    with (
        patch.object(repositories, "update_story", side_effect=update),
        patch.object(services.stories_events, "emit_event_when_story_is_updated") as event,
        patch.object(services.stories_notifications, "notify_when_story_status_change") as notice,
        patch.object(services.stories_notifications, "notify_when_story_workflow_change") as workflow_notice,
    ):
        if failure == "event":
            event.side_effect = marker
        if failure == "notification":
            notice.side_effect = marker
        with pytest.raises(RuntimeError, match="coursework controlled failure"):
            await services.update_story(story, story.version, actor, {"status_id": target.pk})
        await story.arefresh_from_db()
        workflow_notice.assert_not_awaited()
        if failure == "write":
            assert (story.status_id, story.version, story.order) == before
            event.assert_not_awaited()
        else:
            assert (story.status_id, story.version, story.order) == (target.pk, before[1] + 1, 100)
            event.assert_awaited_once()
            assert set(event.await_args.kwargs["updates_attrs"]) == {"status", "order"}
            assert event.await_args.kwargs["story"].version == before[1] + 1
        if failure == "notification":
            notice.assert_awaited_once_with(story=story, status=target.name, emitted_by=actor)
        else:
            notice.assert_not_awaited()
