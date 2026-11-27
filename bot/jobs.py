# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Async render queue: one render at a time globally (free-tier safe),
one active job per chat."""
import asyncio

class RenderQueue:
    def __init__(self):
        self.queue = None  # created in start(), inside the running loop (py3.11+ binds eagerly)
        self.busy_chats = set()
        self._worker = None

    def start(self):
        if self._worker is None:
            self.queue = asyncio.Queue()
            self._worker = asyncio.create_task(self._run())

    async def submit(self, chat_id, job):
        """job: async callable(chat_id). Returns position in line (0 = starts now)."""
        self.busy_chats.add(chat_id)
        position = self.queue.qsize()
        await self.queue.put((chat_id, job))
        return position

    def is_busy(self, chat_id):
        return chat_id in self.busy_chats

    async def _run(self):
        while True:
            chat_id, job = await self.queue.get()
            try:
                await job(chat_id)
            except Exception:
                pass  # handler reports its own failure to the chat
            finally:
                self.busy_chats.discard(chat_id)
                self.queue.task_done()
