(going-further)=
# Going further

These are the hooks you can override as your framework grows. All are optional.

## Dependencies

If an entity can't be written before another one exists, e.g. because it stores the other's id, return the other entity from `_dependencies`. Dirty dependencies are flushed first, even when the user flushes only the dependent entity.

<!-- pyprojkit-example-start test="test/test_examples.py::test_dependencies" show="code" -->
```python
from alchemizer import BaseEntity


class Post(Entity[PostModel]):
    @property
    def _dependencies(self) -> set[BaseEntity]:
        return {self.author}

    def _flush_prep(self):
        # author's id is known by now, even if author was just created
        self._model.set_field("author_id", self.author.user_id)
```
<!-- pyprojkit-example-end -->

`_flush_prep()` is invoked right before an entity is created or updated, making it the place to fill in fields which depend on other entities having been flushed.

Similarly, `_associated_entities` returns the entities which don't exist independently of this one. They're invalidated along with it, and dropped from the identity map when it's deleted.

If a dependency is deleted, or was created and then deleted before ever being flushed, the dependent entity is skipped with a warning rather than written.

## Validation

Override `_flush_check()` to reject changes before anything is written. Use `assert_valid()` to raise an `EntityValidationError`; these are collected across all entities being flushed and raised to the user as a single `ValidationError`, with the messages in its `errors` attribute.

<!-- pyprojkit-example-start test="test/test_examples.py::test_validation" show="code" -->
```python
from alchemizer import assert_valid


class User(Entity[UserModel]):
    def _flush_check(self):
        assert_valid("@" in self.email, f"Invalid email: {self.email}")
```
<!-- pyprojkit-example-end -->

(customizing-flush)=
## Customizing flush

Override the session's `_flush_scope()` context manager to run code around a flush. Before yielding, you can add ordering constraints beyond those implied by `_dependencies` and capture anything you'll need afterward; after yielding, all entities have been flushed.

<!-- pyprojkit-example-start test="test/test_examples.py::test_flush_scope" show="code" -->
```python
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
```
<!-- pyprojkit-example-end -->

Other session hooks:

- `_tolerated_flush_errors`: exception types which a driver may raise without aborting the flush. Useful when your backing store deletes records implicitly, e.g. a cascading delete, so that a later attempt to delete them fails harmlessly. A warning is logged and the entity is considered flushed.
- `_close()`: invoked when exiting the session's context without an error, after flushing.
- `_get_summary()`: describes how many entities are in each state, for logging.

If writing one entity writes another as a side effect, its driver should mark the other as clean and pass it to `sorter.done()`. A `flush_create()` which needs to do further work once its entity has been updated with the new record can be written as a generator: yield the record, then continue.

## Extensions

A `StatefulExtension` holds state which is loaded and discarded along with an entity's model but isn't one of its fields: related entities, or data stored via a separate API. Create it in the entity's `_init()` hook. It's notified via `_setup()` when the entity is loaded and `_teardown()` when it's invalidated. If it reports `_is_changed`, the entity is considered dirty and the extension's `_flush()` is invoked after the entity's fields are written.

<!-- pyprojkit-example-start test="test/test_examples.py::test_extension" show="code" -->
```python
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
```
<!-- pyprojkit-example-end -->

## Descriptors

For common patterns of attribute access:

- `EntityIdDescriptor`: exposes the entity id as a read-only attribute, raising `ReadOnlyError` upon assignment.
- `WriteThroughDescriptor`: exposes a field as a richer object. Assigning the object stores it and writes one of its attributes to the model field, e.g. assigning a `User` to `post.author` sets the `author_id` field.
- `WriteOnceDescriptor`: allows an attribute to be set only once, e.g. the owner of an entity which can't be moved.

<!-- pyprojkit-example-start test="test/test_examples.py::test_descriptors" show="code" -->
```python
from alchemizer import EntityIdDescriptor, WriteThroughDescriptor


class Post(Entity[PostModel]):
    post_id = EntityIdDescriptor()
    author = WriteThroughDescriptor[User]("_author", "user_id", "author_id")
```
<!-- pyprojkit-example-end -->

## Default session

A session created with `default=True` is used by entities instantiated without a `session`, as in the example above. There can be one default session at a time; it's deregistered upon exiting its context or by invoking `deregister_default()`.

The default is tracked per framework, i.e. per class deriving directly from `BaseSession`, so frameworks built on Alchemizer don't interfere with each other.

## Declarative subclasses

Instantiating an entity which is already cached using a subclass of its current class converts the cached object to the subclass and initializes it again. This lets you offer subclasses which describe specific records, such as a `Root` class which always maps to the record with id `root`, and have them be interchangeable with the same record obtained generically.
