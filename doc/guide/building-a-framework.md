(building-a-framework)=
# Building a framework

Here's a complete, minimal framework for users stored in a `dict`. A real one would talk to an API or database instead, but the structure is the same.

## Session

The session holds whatever your drivers need to reach the backing store. Its type parameter is your base entity class.

<!-- pyprojkit-example-start test="test/test_examples.py::test_framework" part="session" show="code" -->
```python
from graphlib import TopologicalSorter
from typing import Any

from alchemizer import BaseDriver, BaseEntity, BaseEntityModel, BaseSession

type Record = dict[str, Any]


class Session(BaseSession["User"]):
    def __init__(self, db: dict[str, Record], **kwargs: Any):
        super().__init__(**kwargs)
        self.db = db
```
<!-- pyprojkit-example-end -->

## Driver

The driver performs the actual reads and writes for one entity. Its type parameters are your session class and the type of object your backing store gives you for a record, which can be anything: here a `dict`, in TriliumAlchemy a pydantic model.

Each `flush_*` method receives the sorter used to order the flush, which most drivers can ignore; see [Customizing flush](#customizing-flush).

<!-- pyprojkit-example-start test="test/test_examples.py::test_framework" part="driver" show="code" -->
```python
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
```
<!-- pyprojkit-example-end -->

`flush_create()` and `flush_update()` return the record as it now exists in the backing store, which becomes the entity's new backing data. If the backing store assigned the id, as it does here, the entity picks it up from the returned record.

## Model

The model declares which driver to use, which field holds the id, and which fields the user may change along with their defaults for new entities.

<!-- pyprojkit-example-start test="test/test_examples.py::test_framework" part="model" show="code" -->
```python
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
```
<!-- pyprojkit-example-end -->

Records are converted to a `dict` of fields using `dict(record)`, which handles mappings and pydantic models. For anything else, override `to_backing_data()`.

## Entity

The entity is what your users see, so its public interface is up to you. Expose fields by reading and writing them through the model, which handles lazy loading and state tracking.

<!-- pyprojkit-example-start test="test/test_examples.py::test_framework" part="entity" show="code" -->
```python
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
```
<!-- pyprojkit-example-end -->

The identity map lookup happens in `__new__()`, so if you customize the constructor's signature, override both `__new__()` and `__init__()` and pass the id and session along as shown.

With more than one kind of entity, define `_get_session_cls()` once in a base class of your own and derive your entities from it.

## Using it

<!-- pyprojkit-example-start test="test/test_examples.py::test_framework" part="usage" show="code stdout" -->
```python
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
```

```text
Loaded: Ada, ada@example.com
Changed: State.UPDATE, stored email: ada@example.com
Reverted: State.CLEAN
Pending: 2 entities
User(id='user1')
    UPDATE
    {name='Ada', email='ada@example.com'->'ada@example.org'}
User(id=None)
    CREATE
    {name='Grace', email=''}
Flushed:
{'id': 'user1', 'name': 'Ada', 'email': 'ada@example.org'}
{'id': 'user2', 'name': 'Grace', 'email': ''}
```
<!-- pyprojkit-example-end -->

Entities also provide `delete()` to mark for deletion, `invalidate()` to discard cached data and pending changes, `refresh()` to reload from the backing store, and `summary()` to describe pending changes. Sessions provide `dirty_set`, `dirty_map`, and `dirty_count` to inspect what's pending.
