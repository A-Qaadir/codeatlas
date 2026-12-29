"""Domain models. Imports services back (the other half of the cycle)."""

from services import list_users  # noqa: F401  (intentional cycle for the demo)


class User:
    def __init__(self, name: str):
        self.name = name

    def describe(self) -> dict:
        return {"name": self.name}
