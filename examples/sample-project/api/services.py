"""Service layer. Imports models — and models imports back, forming a cycle
that CodeAtlas will detect and report as a circular dependency."""

from models import User


def list_users():
    return [User("ada").describe(), User("linus").describe()]


def create_user(name: str):
    return User(name).describe()
