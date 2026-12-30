# Nur so viel, wie die Messprogramme brauchen: Dateien mit festem Namen, abgelegt beim Board
import board


class Path:
    def __init__(self, name):
        self.name = name

    def resolve(self):
        return self

    @property
    def parent(self):
        return Path('')

    def __truediv__(self, name):
        return Path(name)

    def __str__(self):
        return self.name

    def exists(self):
        return board.load(self.name) is not None

    def read_text(self, encoding=None):
        return board.load(self.name)

    def write_text(self, text, encoding=None):
        board.save(self.name, text)
