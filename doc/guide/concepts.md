(concepts)=
# Concepts

| Class | Role |
| --- | --- |
| `BaseSession` | Context in which entities are cached and their changes tracked. Owns the connection to your backing store. Your users create one and call `flush()` on it. |
| `BaseEntity` | An object identified by an id and mapped to a record in the backing store. These are the objects your users work with. |
| `BaseEntityModel` | Tracks an entity's fields: the data as last received from the backing store, and the working copy with the user's changes. One per entity. |
| `BaseDriver` | Fetches, creates, updates, and deletes an entity's record in the backing store. One per entity. |
| `Extension` | Optional state attached to an entity beyond its fields, e.g. a collection of related entities. |

## Entity state

Every entity has a `state`, maintained automatically as the user makes changes:

| State | Meaning | Entered when |
| --- | --- | --- |
| `State.CLEAN` | No pending changes | Loaded, flushed, or changes reverted |
| `State.CREATE` | Pending create | Instantiated without an id, or with an id not found in the backing store |
| `State.UPDATE` | Pending update | A field differs from the backing store |
| `State.DELETE` | Pending delete | `delete()` invoked |

Entities which aren't clean are *dirty*, and are tracked by the session until flushed.

## Flush

`session.flush()` writes all dirty entities; `session.flush(entities)` or `entity.flush()` writes specific entities along with the dirty entities they depend on. A flush:

1. Collects the entities to flush and, recursively, their dirty dependencies.
2. Validates each one. If any are invalid, raises a single `ValidationError` listing every problem; nothing is written.
3. Sorts the entities so that each one follows its dependencies.
4. Invokes each entity's driver to create, update, or delete it, then updates the entity with the record returned by the backing store and marks it clean.

Using a session as a context manager flushes it upon exit, unless an exception was raised.
