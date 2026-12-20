"""Unit tests for SchedulerService."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from src.app.service import scheduler_service as scheduler_module
from src.app.service.scheduler_service import SchedulerService


@pytest.fixture
def scheduler_factory():
    """Provide an isolated SchedulerService factory with mocked dependencies."""
    created_instances = []

    with (
        patch.object(
            BackgroundScheduler,
            "__init__",
            return_value=None,
        ) as scheduler_init,
        patch.object(
            BackgroundScheduler,
            "add_job",
        ) as add_job,
        patch.object(
            BackgroundScheduler,
            "start",
        ) as start,
        patch.object(
            BackgroundScheduler,
            "shutdown",
        ) as shutdown,
        patch.object(
            scheduler_module,
            "PullingService",
        ) as pulling_service_class,
    ):
        pulling_service = Mock()
        pulling_service_class.return_value = pulling_service

        def factory(cron="*/5 * * * *", **options):
            """Create a fresh logical scheduler instance."""
            SchedulerService._instance = None
            SchedulerService._initialized = False

            app_config = SimpleNamespace(
                properties={
                    "scheduler": {
                        "cron": cron,
                    }
                }
            )

            instance = SchedulerService(
                app_config=app_config,
                **options,
            )
            created_instances.append(instance)

            return instance

        yield SimpleNamespace(
            create=factory,
            scheduler_init=scheduler_init,
            add_job=add_job,
            start=start,
            shutdown=shutdown,
            pulling_service=pulling_service,
            pulling_service_class=pulling_service_class,
        )

        SchedulerService._instance = None
        SchedulerService._initialized = False


# ---------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------


def test_singleton_returns_same_instance(scheduler_factory):
    """Verify that multiple constructions return the same instance."""
    scheduler = scheduler_factory.create()

    second_instance = SchedulerService()

    assert second_instance is scheduler


def test_singleton_initializes_only_once(scheduler_factory):
    """Verify that repeated construction does not reinitialize dependencies."""
    scheduler_factory.create()

    SchedulerService()

    scheduler_factory.scheduler_init.assert_called_once()
    scheduler_factory.add_job.assert_called_once()
    scheduler_factory.pulling_service_class.assert_called_once()


def test_singleton_preserves_first_configuration(scheduler_factory):
    """Verify that subsequent configurations do not replace the first one."""
    scheduler = scheduler_factory.create(
        cron="*/5 * * * *",
    )

    second_config = SimpleNamespace(
        properties={
            "scheduler": {
                "cron": "0 0 * * *",
            }
        }
    )

    second_instance = SchedulerService(app_config=second_config)

    assert second_instance is scheduler
    assert scheduler.app_config.properties["scheduler"]["cron"] == "*/5 * * * *"


def test_singleton_initialization_requires_config(scheduler_factory):
    """Verify that the first initialization requires application config."""
    SchedulerService._instance = None
    SchedulerService._initialized = False

    with pytest.raises(
        ValueError,
        match="app_config is required",
    ):
        SchedulerService()


def test_singleton_initialization_failure_can_be_retried(
    scheduler_factory,
):
    """Verify that failed initialization does not mark the singleton ready."""
    SchedulerService._instance = None
    SchedulerService._initialized = False

    app_config = SimpleNamespace(
        properties={
            "scheduler": {
                "cron": "*/5 * * * *",
            }
        }
    )

    scheduler_factory.add_job.side_effect = [
        RuntimeError("Job registration failed"),
        None,
    ]

    with pytest.raises(
        RuntimeError,
        match="Job registration failed",
    ):
        SchedulerService(app_config=app_config)

    assert SchedulerService._initialized is False

    scheduler_factory.add_job.side_effect = None

    scheduler = SchedulerService(app_config=app_config)

    assert scheduler is SchedulerService._instance
    assert SchedulerService._initialized is True


# ---------------------------------------------------------------------
# Scheduler initialization
# ---------------------------------------------------------------------


def test_scheduler_initialization(scheduler_factory):
    """Verify APScheduler initialization and job registration."""
    scheduler = scheduler_factory.create()

    scheduler_factory.scheduler_init.assert_called_once_with()

    scheduler_factory.add_job.assert_called_once()

    job_args = scheduler_factory.add_job.call_args

    assert job_args.args[0] == scheduler.task
    assert job_args.kwargs["id"] == "pulling_task"
    assert job_args.kwargs["replace_existing"] is True
    assert job_args.kwargs["max_instances"] == 1
    assert job_args.kwargs["coalesce"] is True
    assert isinstance(job_args.kwargs["trigger"], CronTrigger)


def test_scheduler_initialization_passes_options(scheduler_factory):
    """Verify that APScheduler options are forwarded correctly."""
    scheduler_factory.create(
        daemon=True,
    )

    scheduler_factory.scheduler_init.assert_called_once_with(
        daemon=True,
    )


# ---------------------------------------------------------------------
# Cron configuration
# ---------------------------------------------------------------------


def test_create_trigger_with_five_fields(scheduler_factory):
    """Verify five-field cron expressions use from_crontab."""
    scheduler = scheduler_factory.create()

    with patch.object(
        CronTrigger,
        "from_crontab",
        return_value=Mock(spec=CronTrigger),
    ) as from_crontab:
        trigger = scheduler.create_trigger("*/5 * * * *")

    from_crontab.assert_called_once_with(
        "*/5 * * * *",
        timezone="UTC",
    )
    assert trigger is from_crontab.return_value


def test_create_trigger_with_six_fields(scheduler_factory):
    """Verify six-field cron expressions support seconds."""
    scheduler = scheduler_factory.create()

    with patch.object(
        scheduler_module,
        "CronTrigger",
    ) as cron_trigger:
        scheduler.create_trigger("10 */5 * * * *")

    cron_trigger.assert_called_once_with(
        second="10",
        minute="*/5",
        hour="*",
        day="*",
        month="*",
        day_of_week="*",
        timezone="UTC",
    )


@pytest.mark.parametrize(
    "cron",
    [
        "",
        " ",
        "* * *",
        "* * * * * * *",
    ],
)
def test_create_trigger_rejects_invalid_expressions(
    scheduler_factory,
    cron,
):
    """Verify invalid cron expressions raise ValueError."""
    scheduler = scheduler_factory.create()

    with pytest.raises(ValueError):
        scheduler.create_trigger(cron)


# ---------------------------------------------------------------------
# Scheduled task
# ---------------------------------------------------------------------


def test_task_executes_pulling_service(scheduler_factory):
    """Verify that the scheduled task delegates to PullingService."""
    scheduler = scheduler_factory.create()

    scheduler.task()

    scheduler_factory.pulling_service.execute.assert_called_once()


def test_task_propagates_pulling_service_errors(scheduler_factory):
    """Verify that task execution errors are propagated."""
    scheduler = scheduler_factory.create()

    scheduler_factory.pulling_service.execute.side_effect = RuntimeError(
        "Pulling failed"
    )

    with pytest.raises(RuntimeError, match="Pulling failed"):
        scheduler.task()


# ---------------------------------------------------------------------
# Signal handling
# ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "signum",
    [
        scheduler_module.signal.SIGTERM,
        scheduler_module.signal.SIGINT,
    ],
)
def test_handle_stop_requests_shutdown(
    scheduler_factory,
    signum,
):
    """Verify that received signals request scheduler shutdown."""
    scheduler = scheduler_factory.create()

    scheduler._stop_requested = False

    scheduler._handle_stop(signum, None)

    assert scheduler._stop_requested is True


def test_execute_main_thread_registers_signal_handlers(
    scheduler_factory,
):
    """Verify that SIGTERM and SIGINT handlers are registered."""
    scheduler = scheduler_factory.create()
    scheduler._stop_requested = True

    with patch.object(
        scheduler_module.signal,
        "signal",
    ) as signal_mock:
        scheduler.execute_main_thread()

    assert signal_mock.call_count == 2

    registered_signals = [call.args[0] for call in signal_mock.call_args_list]

    assert scheduler_module.signal.SIGTERM in registered_signals
    assert scheduler_module.signal.SIGINT in registered_signals


# ---------------------------------------------------------------------
# Scheduler lifecycle
# ---------------------------------------------------------------------


def test_execute_main_thread_starts_scheduler(scheduler_factory):
    """Verify that a stopped scheduler is started."""
    scheduler = scheduler_factory.create()
    scheduler._stop_requested = True

    with (
        patch.object(scheduler_module.signal, "signal"),
        patch.object(
            SchedulerService,
            "running",
            new_callable=lambda: property(lambda self: False),
        ),
    ):
        scheduler.execute_main_thread()

    scheduler_factory.start.assert_called_once()
    scheduler_factory.shutdown.assert_called_once()


def test_execute_main_thread_does_not_restart_running_scheduler(
    scheduler_factory,
):
    """Verify that an already running scheduler is not restarted."""
    scheduler = scheduler_factory.create()
    scheduler._stop_requested = True

    with (
        patch.object(scheduler_module.signal, "signal"),
        patch.object(
            SchedulerService,
            "running",
            new_callable=lambda: property(lambda self: True),
        ),
    ):
        scheduler.execute_main_thread()

    scheduler_factory.start.assert_not_called()
    scheduler_factory.shutdown.assert_called_once()


def test_execute_main_thread_waits_until_stop_requested(
    scheduler_factory,
):
    """Verify that the main thread waits until shutdown is requested."""
    scheduler = scheduler_factory.create()

    sleep_calls = []

    def fake_sleep(seconds):
        sleep_calls.append(seconds)
        scheduler._stop_requested = True

    with (
        patch.object(scheduler_module.signal, "signal"),
        patch.object(
            SchedulerService,
            "running",
            new_callable=lambda: property(lambda self: True),
        ),
        patch.object(
            scheduler_module.time,
            "sleep",
            side_effect=fake_sleep,
        ),
    ):
        scheduler.execute_main_thread()

    assert sleep_calls == [2]
    scheduler_factory.shutdown.assert_called_once()


def test_execute_main_thread_shuts_down_after_sleep_error(
    scheduler_factory,
):
    """Verify scheduler shutdown when the waiting loop raises an error."""
    scheduler = scheduler_factory.create()

    with (
        patch.object(scheduler_module.signal, "signal"),
        patch.object(
            SchedulerService,
            "running",
            new_callable=lambda: property(lambda self: True),
        ),
        patch.object(
            scheduler_module.time,
            "sleep",
            side_effect=RuntimeError("Sleep failed"),
        ),
        pytest.raises(RuntimeError, match="Sleep failed"),
    ):
        scheduler.execute_main_thread()

    scheduler_factory.shutdown.assert_called_once()
