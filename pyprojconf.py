from pyprojkit import (
    GitHubConfig,
    PreflightWorkflowConfig,
    ProjectConfig,
    PythonVersions,
    ReleaseWorkflowConfig,
    RequiresPython,
    create_recommended_tools,
)

config = ProjectConfig(
    packages="alchemizer",
    description="Meta-framework to facilitate development of frameworks using identity map and unit of work patterns",
    requires_python=RequiresPython((3, 12)),
    pinned_python=PythonVersions(3, (12, 14)),
    tools=create_recommended_tools(),
    typed=True,
    python_version_file=True,
    uv_build_backend=True,
    github=GitHubConfig(
        repo="mm21/alchemizer",
        preflight_workflow=PreflightWorkflowConfig(),
        release_workflow=ReleaseWorkflowConfig(),
    ),
    process_readme=True,
)
