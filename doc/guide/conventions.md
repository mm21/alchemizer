(conventions)=
# Conventions

Your entity and session classes are used by two audiences: you (the framework author) and your users. Alchemizer keeps these apart by naming:

- Public members, such as `flush()`, `delete()`, `state`, and `dirty_set`, are for your users and become part of your framework's interface.
- Members prefixed with `_`, such as `_model`, `_dependencies`, and `_flush_check()`, are for you to use and override. They stay out of your users' way, as well as out of their autocompletion and your generated API documentation.

Models, drivers, and extensions aren't user-facing, so their interfaces are public.
