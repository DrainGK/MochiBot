from queue import Queue
from threading import Thread


class DialogueWorker:
    """Run DialogueService work outside the Pygame render loop."""

    def __init__(self, dialogue_service):
        self.dialogue_service = dialogue_service
        self.input_queue = Queue()
        self.output_queue = Queue()
        self._thread = None
        self._running = False

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._running = True
        self._thread = Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self, timeout=1.0):
        self._running = False
        self.input_queue.put(None)
        if self._thread is not None:
            self._thread.join(timeout=timeout)

    def submit(self, user_text: str):
        self.input_queue.put(user_text)

    def _run(self):
        while self._running:
            user_text = self.input_queue.get()
            if user_text is None:
                break
            reply = self.dialogue_service.reply(user_text)
            self.output_queue.put(reply)
