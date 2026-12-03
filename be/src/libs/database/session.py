from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import Depends
from sqlmodel import Session, SQLModel, create_engine

from src.configs import config


class DBSessionManager:
    def __init__(self):
        self.engine = self.create_db_engine(config.db_url)

    def create_db_engine(self, db_url: str):
        return create_engine(db_url, pool_pre_ping=True)

    def create_db_and_tables(self):
        SQLModel.metadata.create_all(self.engine)

    def get_session(self) -> Iterator[Session]:
        with Session(self.engine) as session:
            yield session

    @contextmanager
    def new_session(self) -> Iterator[Session]:
        """A session outside a request: background tasks and the eval CLI."""
        with Session(self.engine) as session:
            yield session


db_manager = DBSessionManager()

SessionDep = Annotated[Session, Depends(db_manager.get_session)]
