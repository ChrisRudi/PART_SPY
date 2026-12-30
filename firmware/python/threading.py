# Am Gerät läuft alles nacheinander, Sperren sind immer frei
class Lock:
    def acquire(self, blocking=True, timeout=-1):
        return True

    def release(self):
        pass


class Event:
    def __init__(self):
        self.on = False

    def set(self):
        self.on = True

    def clear(self):
        self.on = False

    def is_set(self):
        return self.on


class Condition(Lock):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass
