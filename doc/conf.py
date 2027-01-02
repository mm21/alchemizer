"""
Configuration file for the Sphinx documentation builder.

See: https://www.sphinx-doc.org/en/master/usage/configuration.html
"""

import re
import tomllib
from pathlib import Path

from alchemizer import (
    BaseEntity,
    BaseSession,
    Extension,
    ModelContainer,
    StatefulExtension,
)

ROOT_PATH = Path(__file__).resolve().parents[1]

# -- Project information -------------------------------------------------------

project = "Alchemizer"
copyright = "2024, mm21"
author = "mm21"
release = tomllib.loads((ROOT_PATH / "pyproject.toml").read_text())["project"][
    "version"
]

# -- General configuration -----------------------------------------------------

# pyprojkit-general-start
default_role = "any"
toc_object_entries_show_parents = "hide"
# pyprojkit-general-end

extensions = [
    # pyprojkit-extensions-start
    "myst_parser",
    "pyprojkit.sphinx",
    "sphinx.ext.githubpages",
    "sphinx.ext.intersphinx",
    "sphinx_better_fieldlist",
    "sphinx_copybutton",
    # pyprojkit-extensions-end
]

myst_enable_extensions = [
    # pyprojkit-myst-extensions-start
    "attrs_inline",
    "colon_fence",
    "fieldlist",
    # pyprojkit-myst-extensions-end
]

# included in other pages
exclude_patterns = ["_motivation.md"]

# pyprojkit-autodoc2-start
autodoc2_packages = [
    "../src/alchemizer",
]
autodoc2_render_plugin = "pyprojkit.sphinx.MystRenderer"
autodoc2_output_dir = "api"
autodoc2_index_template = None
autodoc2_skip_module_regexes = [r".*\._.*"]
autodoc2_hidden_objects = ["dunder", "private"]
autodoc2_class_inheritance = True
autodoc2_docstrings = "all"
# pyprojkit-autodoc2-end

# Members prefixed with `_` which framework authors are meant to override or use, to be
# documented along with public members. All others are hidden.
AUTHOR_MEMBERS: dict[type, list[str]] = {
    BaseSession: [
        "_close",
        "_flush_scope",
        "_get_summary",
        "_tolerated_flush_errors",
    ],
    BaseEntity: [
        "_associated_entities",
        "_check_state",
        "_delete",
        "_dependencies",
        "_entity_id",
        "_flush_check",
        "_flush_prep",
        "_get_session_cls",
        "_init",
        "_is_clean",
        "_is_create",
        "_is_delete",
        "_is_dirty",
        "_is_update",
        "_model_cls",
        "_repr_fields",
        "_repr_setup_ok",
        "_setup",
        "_summary_extra_post",
        "_summary_extra_pre",
    ],
    ModelContainer: ["_model"],
    Extension: ["_entity", "_setattr"],
    StatefulExtension: ["_flush", "_is_changed", "_setup", "_teardown"],
}


def get_hidden_regex() -> str:
    """
    Get a regex matching the full names of all private members besides the above.
    """
    names: list[str] = []
    for cls, members in AUTHOR_MEMBERS.items():
        # fail the build if a member was renamed or moved, rather than omitting it
        if missing := set(members) - vars(cls).keys() - cls.__annotations__.keys():
            raise ValueError(f"Not defined by {cls.__name__}: {sorted(missing)}")
        names += (f"{cls.__module__}.{cls.__qualname__}.{m}" for m in members)

    allowed = "|".join(re.escape(name) for name in names)
    return rf"(?!(?:{allowed})$).*\._[^.]*(?<!__)"


autodoc2_hidden_objects = ["dunder"]
autodoc2_hidden_regexes = [get_hidden_regex()]

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
}

# -- Options for HTML output ---------------------------------------------------

# pyprojkit-html-start
html_baseurl = "https://mm21.github.io/alchemizer/"
html_theme = "furo"
html_title = f"{project} {release}"
html_static_path = ["_static"]
# pyprojkit-html-end
