import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.dialogue_worker import DialogueWorker


class FakeDialogueService:
    def __init__(self):
        self.inputs = []

    def reply(self, user_text):
        self.inputs.append(user_text)
        return f"reply: {user_text}"


def test_submit_produces_output_without_blocking_main_thread():
    service = FakeDialogueService()
    worker = DialogueWorker(service)
    worker.start()
    try:
        worker.submit("hello")
        reply = worker.output_queue.get(timeout=1.0)
    finally:
        worker.stop()

    assert service.inputs == ["hello"]
    assert reply == "reply: hello"


def test_stop_does_not_hang_when_idle():
    worker = DialogueWorker(FakeDialogueService())
    worker.start()
    worker.stop(timeout=1.0)

    assert worker._thread is not None
    assert not worker._thread.is_alive()


def test_start_is_idempotent():
    worker = DialogueWorker(FakeDialogueService())
    worker.start()
    first_thread = worker._thread
    worker.start()
    try:
        assert worker._thread is first_thread
    finally:
        worker.stop()
