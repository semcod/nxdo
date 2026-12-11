# System Architecture Analysis
<!-- generated in 0.00s -->

## Overview

- **Project**: /home/tom/github/semcod/nxdo
- **Primary Language**: python
- **Languages**: python: 22, md: 14, yaml: 6, txt: 6, shell: 3
- **Analysis Mode**: static
- **Total Functions**: 212
- **Total Classes**: 29
- **Modules**: 53
- **Entry Points**: 45

## Architecture by Module

### src.nxdo.cli
- **Functions**: 27
- **Classes**: 1
- **File**: `cli.py`

### src.nxdo.project_analyzer
- **Functions**: 26
- **Classes**: 1
- **File**: `project_analyzer.py`

### src.nxdo.ticket_generator
- **Functions**: 23
- **File**: `ticket_generator.py`

### src.nxdo.git_reader
- **Functions**: 19
- **Classes**: 2
- **File**: `git_reader.py`

### src.nxdo.providers.openai_compat
- **Functions**: 18
- **Classes**: 3
- **File**: `openai_compat.py`

### src.nxdo.metrics.complexity
- **Functions**: 18
- **Classes**: 4
- **File**: `complexity.py`

### src.nxdo.metrics.hotspots
- **Functions**: 17
- **Classes**: 4
- **File**: `hotspots.py`

### src.nxdo.koru_context
- **Functions**: 12
- **Classes**: 3
- **File**: `koru_context.py`

### scripts.check_import_layers
- **Functions**: 11
- **Classes**: 1
- **File**: `check_import_layers.py`

### src.nxdo.autoupdate
- **Functions**: 10
- **File**: `autoupdate.py`

### src.nxdo.metrics.coupling
- **Functions**: 7
- **Classes**: 1
- **File**: `coupling.py`

### src.nxdo.output
- **Functions**: 5
- **File**: `output.py`

### examples.check-examples
- **Functions**: 4
- **File**: `check-examples.sh`

### src.nxdo.llm_client
- **Functions**: 4
- **Classes**: 1
- **File**: `llm_client.py`

### src.nxdo.models
- **Functions**: 4
- **Classes**: 4
- **File**: `models.py`

### src.nxdo.text_builder
- **Functions**: 3
- **Classes**: 1
- **File**: `text_builder.py`

### src.nxdo.planner
- **Functions**: 2
- **File**: `planner.py`

### src.nxdo.config
- **Functions**: 1
- **Classes**: 1
- **File**: `config.py`

### src.nxdo.providers.base
- **Functions**: 1
- **Classes**: 2
- **File**: `base.py`

## Key Entry Points

Main execution flows into the system:

### src.nxdo.cli.cmd_tickets
> Generate tickets from a plan using planfile integration.
- **Calls**: app.command, typer.Argument, typer.Option, typer.Option, typer.Option, typer.Option, typer.Option, typer.Option

### src.nxdo.cli.cmd_plan
> Generate a 10-task plan for the repository.
- **Calls**: app.command, typer.Argument, typer.Option, typer.Option, typer.Option, typer.Option, typer.Option, src.nxdo.cli._generate_plan

### src.nxdo.cli.cmd_auto
> Auto-generate and sync tickets for the most important work.

This command automatically:
1. Analyzes the project for high-priority issues (hotspots, c
- **Calls**: app.command, typer.Argument, typer.Option, typer.Option, repo.resolve, console.print, src.nxdo.cli._print_auto_health_report, console.print

### src.nxdo.models.TaskPlan.__str__
- **Calls**: LineBuilder, builder.text, builder.line, builder.line, builder.line, builder.line, str, builder.line

### scripts.check_import_layers.main
- **Calls**: sorted, examples.check-examples.print, PACKAGE_ROOT.rglob, scripts.check_import_layers.module_name, violations.extend, examples.check-examples.print, violations.append, scripts.check_import_layers.check_file

### src.nxdo.cli.cmd_metrics
> Display code metrics: complexity, coupling, hotspots.
- **Calls**: app.command, typer.Argument, typer.Option, typer.Option, repo.resolve, console.print, src.nxdo.cli._print_complexity_report, src.nxdo.cli._print_coupling_report

### src.nxdo.cli.main
> Compatibility shim — maps legacy argparse argv to Typer sub-commands.
- **Calls**: src.nxdo.cli._parse_legacy_args, None.resolve, src.nxdo.cli._print_legacy_prompt, src.nxdo.cli._generate_plan, examples.check-examples.print, examples.check-examples.print, Path, int

### src.nxdo.git_reader.GitContext.to_text
- **Calls**: LineBuilder, builder.line, builder.text, builder.line, builder.line, builder.line, builder.line, builder.line

### src.nxdo.cli.cmd_validate
> Validate a saved JSON plan file against the TaskPlan schema.
- **Calls**: app.command, typer.Argument, console.print, json.loads, TaskPlan.model_validate, plan_file.read_text, err_console.print, typer.Exit

### src.nxdo.providers.openai_compat.OpenAICompatProvider._call_api
- **Calls**: retry, self._post_chat, self._parse_success_json, src.nxdo.providers.openai_compat._extract_content, LLMAPIError, self._http_error, retry_if_exception_type, stop_after_attempt

### src.nxdo.cli.cmd_print_prompt
> Print the full prompt that would be sent to the LLM.
- **Calls**: app.command, typer.Argument, typer.Option, typer.Option, PromptInputs, examples.check-examples.print, Path, src.nxdo.cli._render_prompt_text

### src.nxdo.cli.cmd_print_context
> Print the assembled project and git context (no LLM call).
- **Calls**: app.command, typer.Argument, typer.Option, typer.Option, src.nxdo.cli._collect_context_texts, src.nxdo.cli._display_context, Path

### src.nxdo.project_analyzer.ProjectSnapshot.to_text
- **Calls**: lines.extend, None.join, lines.append, lines.append, lines.append, self._format_file_sections, None.join

### src.nxdo.metrics.hotspots.get_critical_bus_factor_files
> Get files with critical bus factor (1-2 authors) + their authors.

Returns:
    [(file_path, author_count, [author_names]), ...]
- **Calls**: bus_factors.items, critical.sort, src.nxdo.metrics.hotspots.calculate_bus_factor, src.nxdo.metrics.hotspots._get_file_authors, critical.append

### src.nxdo.providers.openai_compat.OpenAICompatProvider._post_chat
- **Calls**: httpx.Client, client.post, self._build_payload, self._build_headers

### src.nxdo.cli.app_entry
> Entry point used by the installed `nxdo` script.
- **Calls**: app, src.nxdo.autoupdate.check_for_updates, logger.error

### src.nxdo.git_reader.CommitInfo.__str__
- **Calls**: None.join, len, len

### src.nxdo.providers.openai_compat.OpenAICompatProvider.generate_plan
- **Calls**: self._call_api, src.nxdo.providers.openai_compat._parse_response, ResponseInputs

### src.nxdo.providers.openai_compat.OpenAICompatProvider._http_error
- **Calls**: src.nxdo.providers.openai_compat._extract_error_detail, src.nxdo.providers.openai_compat._http_status_hint, LLMAPIError

### src.nxdo.llm_client.OpenAICompatibleLLMClient.__init__
- **Calls**: OpenAICompatProvider, os.environ.get, os.environ.get

### src.nxdo.llm_client.OpenAICompatibleLLMClient.generate_task_plan
- **Calls**: src.nxdo.llm_client.build_user_prompt, self._provider.generate_plan, PlanRequest

### src.nxdo.project_analyzer.ProjectSnapshot._format_file_sections
- **Calls**: sorted, self.file_contents.items, lines.append

### src.nxdo.project_analyzer._extract_pyproject_metadata
- **Calls**: path.is_file, src.nxdo.project_analyzer._parse_pyproject, path.read_text

### src.nxdo.project_analyzer._extract_cargo_metadata
- **Calls**: path.is_file, src.nxdo.project_analyzer._parse_cargo, path.read_text

### src.nxdo.models.Task.__str__
- **Calls**: self.task_type.value.upper, int, int

### src.nxdo.providers.openai_compat.LLMAPIError.__init__
- **Calls**: None.__init__, super

### src.nxdo.providers.openai_compat.OpenAICompatProvider.__init__
- **Calls**: None.rstrip, src.nxdo.config.get_settings

### src.nxdo.providers.openai_compat.OpenAICompatProvider._build_headers
- **Calls**: os.getenv, os.getenv

### src.nxdo.providers.openai_compat.OpenAICompatProvider._parse_success_json
- **Calls**: response.json, LLMAPIError

### src.nxdo.llm_client.parse_task_plan_response
> Parse a raw JSON string from the LLM into a TaskPlan. (Compatibility wrapper.)
- **Calls**: src.nxdo.providers.openai_compat._parse_response, ResponseInputs

## Process Flows

Key execution flows identified:

### Flow 1: cmd_tickets
```
cmd_tickets [src.nxdo.cli]
```

### Flow 2: cmd_plan
```
cmd_plan [src.nxdo.cli]
```

### Flow 3: cmd_auto
```
cmd_auto [src.nxdo.cli]
```

### Flow 4: __str__
```
__str__ [src.nxdo.models.TaskPlan]
```

### Flow 5: main
```
main [scripts.check_import_layers]
  └─> module_name
  └─ →> print
```

### Flow 6: cmd_metrics
```
cmd_metrics [src.nxdo.cli]
```

### Flow 7: to_text
```
to_text [src.nxdo.git_reader.GitContext]
```

### Flow 8: cmd_validate
```
cmd_validate [src.nxdo.cli]
```

### Flow 9: _call_api
```
_call_api [src.nxdo.providers.openai_compat.OpenAICompatProvider]
  └─ →> _extract_content
```

### Flow 10: cmd_print_prompt
```
cmd_print_prompt [src.nxdo.cli]
```

## Key Classes

### src.nxdo.providers.openai_compat.OpenAICompatProvider
> Provider for OpenRouter or any OpenAI-compatible endpoint.
- **Methods**: 10
- **Key Methods**: src.nxdo.providers.openai_compat.OpenAICompatProvider.__init__, src.nxdo.providers.openai_compat.OpenAICompatProvider.generate_plan, src.nxdo.providers.openai_compat.OpenAICompatProvider._chat_endpoint, src.nxdo.providers.openai_compat.OpenAICompatProvider._call_api, src.nxdo.providers.openai_compat.OpenAICompatProvider._build_system_prompt, src.nxdo.providers.openai_compat.OpenAICompatProvider._build_payload, src.nxdo.providers.openai_compat.OpenAICompatProvider._build_headers, src.nxdo.providers.openai_compat.OpenAICompatProvider._post_chat, src.nxdo.providers.openai_compat.OpenAICompatProvider._http_error, src.nxdo.providers.openai_compat.OpenAICompatProvider._parse_success_json
- **Inherits**: LLMProvider

### src.nxdo.text_builder.LineBuilder
> Single owner of the line-list mutation used to assemble text blocks.
- **Methods**: 3
- **Key Methods**: src.nxdo.text_builder.LineBuilder.__init__, src.nxdo.text_builder.LineBuilder.line, src.nxdo.text_builder.LineBuilder.text

### src.nxdo.llm_client.OpenAICompatibleLLMClient
> Minimal client for OpenRouter or another OpenAI-compatible endpoint.

Kept for backwards compatibili
- **Methods**: 2
- **Key Methods**: src.nxdo.llm_client.OpenAICompatibleLLMClient.__init__, src.nxdo.llm_client.OpenAICompatibleLLMClient.generate_task_plan

### src.nxdo.project_analyzer.ProjectSnapshot
- **Methods**: 2
- **Key Methods**: src.nxdo.project_analyzer.ProjectSnapshot._format_file_sections, src.nxdo.project_analyzer.ProjectSnapshot.to_text

### src.nxdo.models.Task
- **Methods**: 2
- **Key Methods**: src.nxdo.models.Task.__str__, src.nxdo.models.Task.to_dict
- **Inherits**: BaseModel

### src.nxdo.models.TaskPlan
- **Methods**: 2
- **Key Methods**: src.nxdo.models.TaskPlan.__str__, src.nxdo.models.TaskPlan.to_dict
- **Inherits**: BaseModel

### src.nxdo.config.NxdoSettings
> Runtime configuration loaded from environment variables.
- **Methods**: 1
- **Key Methods**: src.nxdo.config.NxdoSettings.api_key
- **Inherits**: BaseSettings

### src.nxdo.git_reader.CommitInfo
- **Methods**: 1
- **Key Methods**: src.nxdo.git_reader.CommitInfo.__str__

### src.nxdo.git_reader.GitContext
- **Methods**: 1
- **Key Methods**: src.nxdo.git_reader.GitContext.to_text

### src.nxdo.providers.base.LLMProvider
> Interface every LLM backend must implement.
- **Methods**: 1
- **Key Methods**: src.nxdo.providers.base.LLMProvider.generate_plan
- **Inherits**: ABC

### src.nxdo.providers.openai_compat.LLMAPIError
> An LLM API failure with structured, actionable detail.

Subclasses :class:`ValueError` so existing c
- **Methods**: 1
- **Key Methods**: src.nxdo.providers.openai_compat.LLMAPIError.__init__
- **Inherits**: ValueError

### src.nxdo.cli.PromptInputs
> Repository, extra context and history depth needed to assemble an LLM prompt.
- **Methods**: 0

### src.nxdo.providers.base.PlanRequest
> User prompt plus project identity forwarded together to the LLM backend.
- **Methods**: 0

### src.nxdo.providers.openai_compat.ResponseInputs
> Raw LLM response text plus the metadata needed to parse it into a TaskPlan.
- **Methods**: 0

### src.nxdo.koru_context.KoruOperation
> A single koru operation available for task planning.
- **Methods**: 0

### src.nxdo.koru_context.KoruProjectState
> Current project state as seen by koru.
- **Methods**: 0

### src.nxdo.koru_context.KoruContext
> Full koru context for enriching the nxdo LLM prompt.
- **Methods**: 0

### src.nxdo.metrics.complexity.LineCounts
> Line tallies for a single source file.
- **Methods**: 0
- **Inherits**: NamedTuple

### src.nxdo.metrics.complexity.ImportBreakdown
> Import classification and total import count for a single source file.
- **Methods**: 0
- **Inherits**: NamedTuple

### src.nxdo.metrics.complexity.TypeCoverage
> Function annotation coverage for a single source file.
- **Methods**: 0
- **Inherits**: NamedTuple

## Data Transformation Functions

Key functions that process and transform data:

### src.nxdo.cli.cmd_validate
> Validate a saved JSON plan file against the TaskPlan schema.
- **Output to**: app.command, typer.Argument, console.print, json.loads, TaskPlan.model_validate

### src.nxdo.cli._parse_legacy_args
> Parse legacy argparse-style argv; unknown flags are ignored.
- **Output to**: argparse.ArgumentParser, parser.add_argument, parser.parse_known_args

### src.nxdo.git_reader._format_file_summary
> Format file frequency summary as a list of strings.
- **Output to**: sorted, file_freq.items

### src.nxdo.git_reader._parse_commit_metadata
> Parse a commit metadata line and return hash, author, date, message.
- **Output to**: line.split, len

### src.nxdo.git_reader._parse_commits
> Parse git log output into list of CommitInfo objects.
- **Output to**: log_raw.splitlines, src.nxdo.git_reader._finalize_commit, src.nxdo.git_reader._parse_commit_metadata, src.nxdo.git_reader._finalize_commit, line.strip

### src.nxdo.providers.openai_compat.OpenAICompatProvider._parse_success_json
- **Output to**: response.json, LLMAPIError

### src.nxdo.providers.openai_compat._parse_json_response
> Parse JSON from raw response with error handling.
- **Output to**: json.loads, isinstance, ValueError, ValueError, type

### src.nxdo.providers.openai_compat._parse_tasks_from_data
> Parse tasks from the parsed plan JSON.
- **Output to**: enumerate, plan_json.get, tasks.append, src.nxdo.providers.openai_compat._create_task_from_dict

### src.nxdo.providers.openai_compat._parse_response
> Parse and validate the raw JSON response from the LLM.
- **Output to**: src.nxdo.providers.openai_compat._strip_markdown_fences, src.nxdo.providers.openai_compat._parse_json_response, src.nxdo.providers.openai_compat._parse_tasks_from_data, TaskPlan, plan_json.get

### src.nxdo.llm_client.parse_task_plan_response
> Parse a raw JSON string from the LLM into a TaskPlan. (Compatibility wrapper.)
- **Output to**: src.nxdo.providers.openai_compat._parse_response, ResponseInputs

### src.nxdo.koru_context._format_operation_entry
> Render a single operation as its prompt lines.
- **Output to**: None.join, entry_lines.append

### src.nxdo.koru_context._format_operations_for_llm
> Format koru operations as structured text for LLM prompt.
- **Output to**: src.nxdo.koru_context._group_operations_by_domain, sorted, None.join, by_domain.items, _DOMAIN_LABELS.get

### src.nxdo.koru_context._format_ticket_line
> Render a single open ticket as its prompt line.
- **Output to**: ticket.get, ticket.get, ticket.get, ticket.get, ticket.get

### src.nxdo.koru_context._format_ticket_lines
> Render open-ticket header, first five tickets and overflow note.
- **Output to**: lines.append, len, lines.append, src.nxdo.koru_context._format_ticket_line, len

### src.nxdo.koru_context._format_project_state_for_llm
> Format current koru project state for LLM prompt.
- **Output to**: state_lines.extend, state_lines.append, state_lines.append, state_lines.append, None.join

### src.nxdo.metrics.hotspots._parse_commit_header
> Return (hash, author) from a ``%H|%an`` log line, or None.
- **Output to**: line.split, len, None.strip

### src.nxdo.metrics.hotspots._parse_commit_log
> Parse ``git log --numstat`` output into commits and total churn.
- **Output to**: None.split, stdout.strip, src.nxdo.metrics.hotspots._parse_commit_header, line.startswith, commits.append

### src.nxdo.metrics.coupling._parse_commit_files
> Split ``git log --name-only`` output into per-commit file lists.
- **Output to**: None.split, commits.append, log_output.strip, all, commits.append

### src.nxdo.project_analyzer.ProjectSnapshot._format_file_sections
- **Output to**: sorted, self.file_contents.items, lines.append

### src.nxdo.project_analyzer._parse_pyproject_tomllib
- **Output to**: data.get, tomllib.loads, isinstance, str, str

### src.nxdo.project_analyzer._parse_pyproject
- **Output to**: src.nxdo.project_analyzer._parse_pyproject_tomllib, re.search, re.search, name_match.group, desc_match.group

### src.nxdo.project_analyzer._parse_package_json
- **Output to**: json.loads, isinstance, pkg_file.read_text, str, str

### src.nxdo.project_analyzer._parse_cargo
- **Output to**: re.search, re.search, name_match.group, desc_match.group

### src.nxdo.project_analyzer._format_tree_node
- **Output to**: entry.is_dir

### scripts.check_import_layers._format_violation
- **Output to**: getattr, path.relative_to

## Behavioral Patterns

### recursion__entry_lines
- **Type**: recursion
- **Confidence**: 0.90
- **Functions**: src.nxdo.project_analyzer._entry_lines

## Public API Surface

Functions exposed as public API (no underscore prefix):

- `src.nxdo.cli.cmd_tickets` - 18 calls
- `src.nxdo.cli.cmd_plan` - 13 calls
- `src.nxdo.cli.cmd_auto` - 12 calls
- `scripts.check_import_layers.main` - 12 calls
- `src.nxdo.cli.cmd_metrics` - 11 calls
- `src.nxdo.cli.main` - 11 calls
- `src.nxdo.git_reader.GitContext.to_text` - 10 calls
- `src.nxdo.planner.generate_next_tasks` - 10 calls
- `src.nxdo.cli.cmd_validate` - 9 calls
- `src.nxdo.output.render_plan` - 9 calls
- `src.nxdo.cli.cmd_print_prompt` - 8 calls
- `src.nxdo.git_reader.read_git_context` - 8 calls
- `src.nxdo.koru_context.build_koru_context` - 8 calls
- `src.nxdo.metrics.coupling.get_coupling_clusters` - 8 calls
- `src.nxdo.cli.cmd_print_context` - 7 calls
- `src.nxdo.metrics.coupling.collect_coupling_matrix` - 7 calls
- `src.nxdo.project_analyzer.ProjectSnapshot.to_text` - 7 calls
- `scripts.check_import_layers.check_file` - 7 calls
- `src.nxdo.ticket_generator.sync_to_todo_md` - 6 calls
- `src.nxdo.project_analyzer.analyze_project` - 6 calls
- `src.nxdo.output.render_context` - 5 calls
- `src.nxdo.metrics.hotspots.get_critical_bus_factor_files` - 5 calls
- `src.nxdo.output.render_plan_json` - 4 calls
- `src.nxdo.autoupdate.check_for_updates` - 4 calls
- `src.nxdo.ticket_generator.export_to_planfile_yaml` - 4 calls
- `src.nxdo.metrics.complexity.collect_file_metrics` - 4 calls
- `src.nxdo.metrics.hotspots.identify_bug_hotspots` - 4 calls
- `src.nxdo.metrics.hotspots.calculate_bus_factor` - 4 calls
- `scripts.check_import_layers.module_name` - 4 calls
- `src.nxdo.cli.app_entry` - 3 calls
- `src.nxdo.providers.openai_compat.OpenAICompatProvider.generate_plan` - 3 calls
- `src.nxdo.llm_client.OpenAICompatibleLLMClient.generate_task_plan` - 3 calls
- `src.nxdo.ticket_generator.sync_to_planfile` - 3 calls
- `src.nxdo.config.get_settings` - 2 calls
- `src.nxdo.llm_client.parse_task_plan_response` - 2 calls
- `src.nxdo.ticket_generator.task_plan_to_tickets` - 2 calls
- `scripts.check_import_layers.resolve_import` - 2 calls
- `src.nxdo.llm_client.build_user_prompt` - 1 calls
- `src.nxdo.text_builder.LineBuilder.line` - 1 calls
- `src.nxdo.text_builder.LineBuilder.text` - 1 calls

## System Interactions

How components interact:

```mermaid
graph TD
    cmd_tickets --> command
    cmd_tickets --> Argument
    cmd_tickets --> Option
    cmd_plan --> command
    cmd_plan --> Argument
    cmd_plan --> Option
    cmd_auto --> command
    cmd_auto --> Argument
    cmd_auto --> Option
    cmd_auto --> resolve
    __str__ --> LineBuilder
    __str__ --> text
    __str__ --> line
    main --> sorted
    main --> print
    main --> rglob
    main --> module_name
    main --> extend
    cmd_metrics --> command
    cmd_metrics --> Argument
    cmd_metrics --> Option
    cmd_metrics --> resolve
    main --> _parse_legacy_args
    main --> resolve
    main --> _print_legacy_prompt
    main --> _generate_plan
    to_text --> LineBuilder
    to_text --> line
    to_text --> text
    cmd_validate --> command
```

## Reverse Engineering Guidelines

1. **Entry Points**: Start analysis from the entry points listed above
2. **Core Logic**: Focus on classes with many methods
3. **Data Flow**: Follow data transformation functions
4. **Process Flows**: Use the flow diagrams for execution paths
5. **API Surface**: Public API functions reveal the interface

## Context for LLM

Maintain the identified architectural patterns and public API surface when suggesting changes.