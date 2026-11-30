from pathlib import Path
W=Path(__file__).resolve().parent;P=W.parent/'source_resolution_20261127';OLD=P/'project';R=W/'project'
for name in ['expanded_n8.py','evaluate_expanded_saved.py','verify_adapter.py','verify_tier_report.py','launch.zsh','evaluate.zsh','monitor.zsh','install_bundle.py','verify_capacity.py']:
 s=(P/name).read_text().replace(str(OLD),str(R)).replace('20261127_SOURCE_RESOLVED_N8_V1','20261127_SOURCE_RESOLVED2_N8_V1').replace('GPTOSS_SOURCE_RESOLVED_N8_20261127_01','GPTOSS_SOURCE_RESOLVED2_N8_20261127_01').replace(str(P),str(W));(W/name).write_text(s)
# The current profile is a new source/schema revision, preserving original core.
s=(P/'build_stage.py').read_text();s=s.replace("OLD=M.parent/'NLTLv2.0'", "OLD=M/'source_resolution_20261127/project'").replace("BASE='outputs/audits/20261127_EXPANDED_READY_N8_V1'", "BASE='outputs/audits/20261127_SOURCE_RESOLVED_N8_V1'").replace("A='outputs/audits/20261127_SOURCE_RESOLVED_N8_V1'", "A='outputs/audits/20261127_SOURCE_RESOLVED2_N8_V1'")
a=s.index('# Exact pure preparation proof reuse:');b=s.index('# Projection excludes saved model outputs',a);s=s[:a]+s[b:]
# Preserve source proof and equivalent copied parse-base identity. A byte hash
# alone is insufficient when RDF contains relative IRIs; graph equivalence is checked.
needle="population[(p['sha256'],owner,str(Path(p['original_file']).resolve()))]=binding['admitted_nodes']"
s=s.replace(needle,needle+"\n  copied=OLD/p['file']\n  assert sha(copied)==p['sha256']\n  with literal_identity():original_graph=Graph().parse(p['original_file']);copied_graph=Graph().parse(copied)\n  assert isomorphic(original_graph,copied_graph),'PREVIOUS_PARSE_BASE_CHANGED'\n  population[(p['sha256'],owner,str(copied.resolve()))]=binding['admitted_nodes']")
s=s.replace('source_resolved_n8_20261127/','source_resolved2_n8_20261127/').replace('V0130_SOURCE_SCHEMA_REVISION1_N8_20261127','V0130_SOURCE_SCHEMA_REVISION2_N8_20261127').replace('source_schema_revision=1','source_schema_revision=2').replace('source_schema_revision=1','source_schema_revision=2').replace('schema_revision=1','schema_revision=2')
s=s.replace("source_selection_software_and_representation_metadata_revision=1", "source_selection_software_and_representation_metadata_revision=2")
s=s.replace("'Existing explicit active property/owner mappings, retained source and input population proofs, model context readiness. No old model performance used. New explicit representation declarations are recorded separately from restored existing relationships; source/schema revision 1.'", "'Source/schema revision 2: explicit source-subject declarations, inherited path inference and bounded evidence selection; input population/source/context readiness checked without model scores. No missing component or regulatory fact invented.'")
a=s.index('external_controls={str(W/n):sha(W/n) for n in [');b=s.index(']},expansion_basis=',a)
names=['expanded_n8.py','evaluate_expanded_saved.py','assess_final.py','verify_capacity.py','build_stage.py','launch.zsh','evaluate.zsh','monitor.zsh','verify_adapter.py','verify_tier_report.py','FINAL_READINESS.json','MAPPING_RESOLUTION_LEDGER.json','SCHEMA_SELECTION_CHANGE.json','INHERITED_PATH_FIX.json','ROUND2_REPORT.txt','ROUND2_SUMMARY.json','FINAL_MAPPING_DIFF.json','ALL_99_DISPOSITIONS.json','GENERATION_PACKET_VERIFICATION.json','verify_installed_profile.py']
s=s[:a]+"external_controls={str(W/n):sha(W/n) for n in "+repr(names)+s[b+1:]
s=s.replace("max_workers=4", "max_workers=6").replace('Isolated source/schema revision; prior 73 profile', 'Isolated source/schema revision 2; prior 169 profile')
(W/'build_stage.py').write_text(s)
