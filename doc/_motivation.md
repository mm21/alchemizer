Suppose you're wrapping a remote API, a database, or a tree of files, and you want your users to work with plain Python objects: get an object, set some attributes, and have the right calls made on their behalf. Doing this well takes the same machinery every time:

- **Identity map**: asking for the same record twice should give the same object, so that changes made in one place are seen everywhere.
- **Lazy loading**: a record should be fetched when it's first needed, and not again.
- **Change tracking**: you need to know which objects are new, modified, or deleted, and which fields changed. Setting a field back to its original value shouldn't result in a write.
- **Unit of work**: pending changes should be validated together, then written in an order which respects the dependencies between them.

Alchemizer provides this machinery as a set of base classes. You supply what's specific to your domain: what a record's fields are and how to fetch, create, update, and delete it. The result is a framework of your own, in the style of an ORM, for whatever backing store you have.

It was extracted from [TriliumAlchemy](https://github.com/mm21/trilium-alchemy), an SDK for [Trilium Notes](https://github.com/TriliumNext/Trilium), which is built on it.
