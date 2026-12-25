Read and edit actual public Tenzu files. Scope: mechanically move the script classifier out of the language HTTP serializer. Read src/system/serializers.py and src/system/services.py first. Use at most eight tools. Stop once files are written. No network, installs, or access outside this repository. Output a short summary.
task: extract language script classification
constraints:
  new_module: system.language_scripts
  move: [ScriptType, get_script_type]
  keep_reexports_from_system_serializers: [ScriptType, get_script_type]
  system_services_get_script_type_from: system.language_scripts
  unchanged_system_services_imports: [LanguageSerializer, TextDirection]
  behavior: preserve classifier results and enum values for every input
  edit_scope: [system.language_scripts, system.serializers, system.services]
  modify_tests: false
Acceptance: class and function definitions must originate in language_scripts.py, old exports must be aliases of the same objects, and no files except edit_scope may change.