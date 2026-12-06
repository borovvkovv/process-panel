class FakeFolderPicker:
    """Folder picker controlled by tests."""

    def __init__(self) -> None:
        self.selected: str | None = None
        self.error: OSError | None = None
        self.calls = 0

    async def pick(self) -> str | None:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.selected
