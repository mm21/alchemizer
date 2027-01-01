"""
Examples shown in documentation.

Those which aren't self-contained build on the minimal framework defined below; its
details are hidden from the documentation, as are checks of the resulting behavior.
"""

# pyright: reportGeneralTypeIssues=false
# - examples define type aliases using `type`, which pyright rejects within a function

from graphlib import TopologicalSorter
from typing import Any
from unittest.mock import Mock

from pytest import mark, raises

from alchemizer import (
    BaseDriver,
    BaseEntity,
    BaseEntityModel,
    BaseSession,
    ReadOnlyError,
    State,
    ValidationError,
)

type Record = dict[str, Any]


class Session(BaseSession["Entity"]):
    """
    Session for records stored in a `dict`, logging operations in order.
    """

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.db: dict[str, Record] = {}
        self.log: list[str] = []
        self.avatars: dict[str, bytes] = {}

    def upload_avatar(self, user_id: str, image: bytes):
        self.avatars[user_id] = image


class Driver(BaseDriver[Any, Record]):
    def fetch(self) -> Record | None:
        return self.session.db.get(self.entity._entity_id)

    def flush_create(self, sorter: TopologicalSorter) -> Record:
        assert self.entity._model.working_data is not None
        entity_id = f"{type(self.entity).__name__.lower()}{len(self.session.db) + 1}"
        record = {"id": entity_id, **self.entity._model.working_data}
        self.session.db[entity_id] = record
        self.session.log.append(f"create {entity_id}")
        return record

    def flush_update(self, sorter: TopologicalSorter) -> Record:
        record = self.session.db[self.entity._entity_id]
        record.update(self.entity._model.get_changed_fields())
        self.session.log.append(f"update {self.entity._entity_id}")
        return record

    def flush_delete(self, sorter: TopologicalSorter) -> None:
        del self.session.db[self.entity._entity_id]
        self.session.log.append(f"delete {self.entity._entity_id}")


class Model(BaseEntityModel[Record, Driver]):
    fields: dict[str, Any]

    @property
    def driver_cls(self) -> type[Driver]:
        return Driver

    @property
    def entity_id_field(self) -> str:
        return "id"

    @property
    def update_fields(self) -> list[str]:
        return list(self.fields)

    @property
    def default_fields(self) -> dict[str, Any]:
        return self.fields


class UserModel(Model):
    fields = {"name": "", "email": ""}


class PostModel(Model):
    fields = {"title": "", "author_id": None}


class Entity[ModelT: Model](BaseEntity[Any, ModelT, Record]):
    model_cls: type[ModelT]

    def __init__(self, entity_id: str | None = None, session: Any = None):
        super().__init__(entity_id=entity_id, session=session)

    @property
    def _model_cls(self) -> type[ModelT]:
        return self.model_cls

    @classmethod
    def _get_session_cls(cls) -> type[Session]:
        return Session


class User(Entity[UserModel]):
    model_cls = UserModel

    @property
    def user_id(self) -> str | None:
        return self._entity_id


@mark.example
def test_framework():
    # example: part session
    from graphlib import TopologicalSorter
    from typing import Any

    from alchemizer import BaseDriver, BaseEntity, BaseEntityModel, BaseSession

    type Record = dict[str, Any]

    class Session(BaseSession["User"]):
        def __init__(self, db: dict[str, Record], **kwargs: Any):
            super().__init__(**kwargs)
            self.db = db

    # example: part driver
    class UserDriver(BaseDriver[Session, Record]):
        @property
        def user_id(self) -> str:
            assert self.entity._entity_id
            return self.entity._entity_id

        def fetch(self) -> Record | None:
            return self.session.db.get(self.user_id)

        def flush_create(self, sorter: TopologicalSorter) -> Record:
            assert self.entity._model.working_data is not None
            user_id = f"user{len(self.session.db) + 1}"
            record = {"id": user_id, **self.entity._model.working_data}
            self.session.db[user_id] = record
            return record

        def flush_update(self, sorter: TopologicalSorter) -> Record:
            record = self.session.db[self.user_id]
            record.update(self.entity._model.get_changed_fields())
            return record

        def flush_delete(self, sorter: TopologicalSorter) -> None:
            del self.session.db[self.user_id]

    # example: part model
    class UserModel(BaseEntityModel[Record, UserDriver]):
        @property
        def driver_cls(self) -> type[UserDriver]:
            return UserDriver

        @property
        def entity_id_field(self) -> str:
            return "id"

        @property
        def update_fields(self) -> list[str]:
            return ["name", "email"]

        @property
        def default_fields(self) -> dict[str, Any]:
            return {"name": "", "email": ""}

    # example: part entity
    class User(BaseEntity[Session, UserModel, Record]):
        def __new__(cls, user_id: str | None = None, session: Session | None = None):
            return super().__new__(cls, entity_id=user_id, session=session)

        def __init__(self, user_id: str | None = None, session: Session | None = None):
            super().__init__(entity_id=user_id, session=session)

        @property
        def user_id(self) -> str | None:
            return self._entity_id

        @property
        def name(self) -> str:
            return self._model.get_field("name", str)

        @name.setter
        def name(self, value: str):
            self._model.set_field("name", value)

        @property
        def email(self) -> str:
            return self._model.get_field("email", str)

        @email.setter
        def email(self, value: str):
            self._model.set_field("email", value)

        @property
        def _model_cls(self) -> type[UserModel]:
            return UserModel

        @classmethod
        def _get_session_cls(cls) -> type[Session]:
            return Session

    # example: part usage
    from alchemizer import State

    db = {"user1": {"id": "user1", "name": "Ada", "email": "ada@example.com"}}

    with Session(db, default=True) as session:
        ada = User("user1")

        # identity map: one object per id per session
        assert User("user1") is ada

        # loaded upon first access
        print(f"Loaded: {ada.name}, {ada.email}")

        # changes are tracked, but not yet written
        ada.email = "ada@example.org"
        print(f"Changed: {ada.state}, stored email: {db['user1']['email']}")

        # reverting a change makes the entity clean again
        ada.email = "ada@example.com"
        print(f"Reverted: {ada.state}")

        ada.email = "ada@example.org"

        # no id: pending create
        grace = User()
        grace.name = "Grace"
        assert grace.state is State.CREATE

        print(f"Pending: {session.dirty_count} entities")
        print(ada.summary())
        print(grace.summary())

    # changes are flushed upon exiting the context
    print("Flushed:")
    for record in db.values():
        print(record)
    assert grace.user_id == "user2"


@mark.example
def test_dependencies():
    from alchemizer import BaseEntity

    class Post(Entity[PostModel]):
        @property
        def _dependencies(self) -> set[BaseEntity]:
            return {self.author}

        def _flush_prep(self):
            # author's id is known by now, even if author was just created
            self._model.set_field("author_id", self.author.user_id)

        # example: off
        model_cls = PostModel
        author: User

    session = Session()
    post = Post(session=session)
    post.author = User(session=session)

    # flushing only the post also flushes its author first
    post.flush()
    assert session.log == ["create user1", "create post2"]
    assert session.db["post2"]["author_id"] == "user1"


@mark.example
def test_validation():
    from alchemizer import assert_valid

    class User(Entity[UserModel]):
        def _flush_check(self):
            assert_valid("@" in self.email, f"Invalid email: {self.email}")

        # example: off
        model_cls = UserModel

        @property
        def email(self) -> str:
            return self._model.get_field("email", str)

    session = Session()
    user = User(session=session)
    user._model.set_field("email", "invalid")

    with raises(ValidationError) as exc_info:
        session.flush()
    assert len(exc_info.value.errors) == 1
    assert "Invalid email: invalid" in exc_info.value.errors[0]
    assert not session.db

    user._model.set_field("email", "ada@example.com")
    session.flush()
    assert session.db["user1"]["email"] == "ada@example.com"


@mark.example
def test_flush_scope():
    from contextlib import contextmanager

    from alchemizer import BaseSession

    class Session(BaseSession[Entity]):
        @contextmanager
        def _flush_scope(self, entities, sorter):
            # flush all creates before any deletes
            creates = {e for e in entities if e._is_create}
            for entity in entities:
                if entity._is_delete:
                    sorter.add(entity, *creates)

            yield

            self.connection.commit()

        # example: off
        def __init__(self):
            super().__init__()
            self.db: dict[str, Record] = {"old": {"id": "old", "name": "", "email": ""}}
            self.log: list[str] = []
            self.connection = Mock()

    session = Session()
    User("old", session=session).delete()
    for _ in range(3):
        User(session=session)

    session.flush()
    assert len(session.log) == 4
    assert session.log[-1] == "delete old"
    session.connection.commit.assert_called_once_with()


@mark.example
def test_extension():
    from alchemizer import StatefulExtension

    class Avatar(StatefulExtension[Record]):
        _image: bytes | None = None
        _changed: bool = False

        @property
        def _is_changed(self) -> bool:
            return self._changed

        def _setattr(self, obj: bytes):
            self._model.setup_check()
            self._image, self._changed = obj, True
            self._entity._check_state()

        def _setup(self, model: Record | None):
            self._image, self._changed = None, False

        def _teardown(self):
            self._image, self._changed = None, False

        def _flush(self) -> Record | None:
            self._entity.session.upload_avatar(self._entity._entity_id, self._image)
            return None

    # example: off
    class AvatarUser(User):
        def _init(self):
            self._avatar = Avatar(self)

    session = Session()
    session.db["ada"] = {"id": "ada", "name": "Ada", "email": ""}
    user = AvatarUser("ada", session=session)
    user._avatar._setattr(b"image")
    assert user.state is State.UPDATE

    session.flush()
    assert session.avatars == {"ada": b"image"}
    assert user.state is State.CLEAN


@mark.example
def test_descriptors():
    from alchemizer import EntityIdDescriptor, WriteThroughDescriptor

    class Post(Entity[PostModel]):
        post_id = EntityIdDescriptor()
        author = WriteThroughDescriptor[User]("_author", "user_id", "author_id")

        # example: off
        model_cls = PostModel

    session = Session()
    session.db["ada"] = {"id": "ada", "name": "Ada", "email": ""}
    session.db["post"] = {"id": "post", "title": "", "author_id": None}
    ada = User("ada", session=session)
    post = Post("post", session=session)

    post.author = ada
    assert post.author is ada
    assert post._model.get_field("author_id", str) == "ada"

    assert post.post_id == "post"
    with raises(ReadOnlyError):
        post.post_id = "other"  # type: ignore[assignment]
