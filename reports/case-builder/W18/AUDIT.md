# W18 audit

Static review confirms the exporter emits `org.hpcclient.openfoamlint` and `org.hpcclient.openfoamcasestudio` with `plugin_api: 1`; the current versions remain 0.3.0 and 0.4.0. Payload generation classifies declarative JSON/templates/Markdown and rejects unclassified files. The regression verifies manifest hashes and rejects `.py` payload files. It does not prove host-validator compatibility or offline installation without execution.

Result: PARTIAL; packaging and export tests were not run in the required VM this round. No published plugin directories were edited.

