from pathlib import Path
W=Path(__file__).resolve().parent;M=W.parent;R=W/'project';previous=M/'expanded_n8_preparation_20261127';OLD=M.parent/'NLTLv2.0'
for name in ['expanded_n8.py','evaluate_expanded_saved.py','verify_adapter.py','verify_tier_report.py','launch.zsh','evaluate.zsh']:
 text=(previous/name).read_text().replace(str(OLD),str(R)).replace('20261127_EXPANDED_READY_N8_V1','20261127_SOURCE_RESOLVED_N8_V1').replace('GPTOSS_EXPANDED_N8_20261127_01','GPTOSS_SOURCE_RESOLVED_N8_20261127_01').replace(str(previous),str(W))
 text=text.replace("R=W.parent.parent/'NLTLv2.0'","R=W/'project'")
 if name.endswith('.zsh'):text=text.replace('$PWD/../MVP/checker_fixes_2026-11-26/test_dependencies',str(M/'checker_fixes_2026-11-26/test_dependencies'))
 (W/name).write_text(text)
text=(previous/'build_stage.py').read_text()
text=text.replace("W=Path(__file__).resolve().parent;M=W.parent;R=M.parent/'NLTLv2.0';STAGE=W/'stage';A='outputs/audits/20261127_EXPANDED_READY_N8_V1';BASE='outputs/audits/20261127_ITERATIVE_PLAIN_FEEDBACK_DEVELOPMENT20_N5_V1'", "W=Path(__file__).resolve().parent;M=W.parent;OLD=M.parent/'NLTLv2.0';R=W/'project';STAGE=W/'stage';A='outputs/audits/20261127_SOURCE_RESOLVED_N8_V1';BASE='outputs/audits/20261127_EXPANDED_READY_N8_V1'")
# Read old evaluation labels/proofs only in independent preparation; no old model
# response or score is consulted. New code/schema identities are frozen separately.
text=text.replace("original=load(R/BASE/'plan.json');oldselection=load(R/original['evaluation_selection']);oldcases={c['case_id']:c for c in oldselection['cases']};template=load(R/original['manifests']['I2-005']);authority=", "original=load(OLD/BASE/'plan.json');oldselection=load(OLD/original['evaluation_selection']);oldcases={c['case_id']:c for c in oldselection['cases'] if c.get('evaluation_tier')=='EXISTING_REVIEWED20_SUBSET'};template=load(OLD/original['manifests']['I2-005']);authority=")
text=text.replace("oldbindings=load(R/template['evaluation_bindings']);prior={}", "oldbindings=load(OLD/template['evaluation_bindings']);prior={};population={}")
text=text.replace("if p.get('complete_rdfs_population_proof') and p.get('scope_definition_matches'):prior[(p['sha256'],p['scope_definition_sha256'])]=load(R/p['binding_file'])", """if p.get('complete_rdfs_population_proof') and p.get('scope_definition_matches'):
  binding=load(OLD/p['binding_file']);prior[(p['sha256'],p['scope_definition_sha256'])]=binding
  owner=load(OLD/load(OLD/original['manifests'][p['requirement_id']])['scope_files'][p['requirement_id']])['focus_set']['owner_class']
  population[(p['sha256'],owner,str(Path(p['original_file']).resolve()))]=binding['admitted_nodes']""")
text=text.replace("with literal_identity():g=Graph().parse(file)\n owner=URIRef(scope['focus_set']['owner_class']);nodes=sorted({str(n) for n in representation_graph(g,schema.graph).subjects(RDF.type,owner)})", """owner=URIRef(scope['focus_set']['owner_class']);population_key=(h,str(owner),str(file.resolve()))
 if population_key in population:nodes=population[population_key];reused=True
 else:
  with literal_identity():g=Graph().parse(file)
  nodes=sorted({str(n) for n in representation_graph(g,schema.graph).subjects(RDF.type,owner)});reused=False""")
text=text.replace("check=validate_data_scope(g,schema.graph,decl['context'],binding,h)", "check=dict(valid=True) if reused else validate_data_scope(g,schema.graph,decl['context'],binding,h)")
text=text.replace("if previous and previous.get('counterfactual'):file=str(R/previous['counterfactual']);verified=True", "if previous and previous.get('counterfactual'):file=str(OLD/previous['counterfactual']);verified=True")
text=text.replace("expanded_n8_20261127/", "source_resolved_n8_20261127/")
text=text.replace("if not prep['base_ready']:save(STAGE/prep['scope_file'],prep['scope'])", "save(STAGE/prep['scope_file'],prep['scope'])")
text=text.replace("freeze=copy.deepcopy(load(R/original['freeze_lock']));freeze.update(snapshot_id='V0130_EXPANDED_N8_20261127',historical_results_unchanged=True,model_calls=0)", """freeze=copy.deepcopy(load(OLD/original['freeze_lock']));freeze.update(snapshot_id='V0130_SOURCE_SCHEMA_REVISION1_N8_20261127',historical_results_unchanged=True,model_calls=0,source_schema_revision=1)
 # Pin actual source/schema revision; do not reuse old hashes for changed files.
 freeze['files']={name:sha(R/name) for name in freeze['files']}
 for folder,pattern in [('src/nltlv2','*.py'),('tests','*.py'),('prompts','*.txt'),('evaluation','*.py')]:
  for f in (R/folder).glob(pattern):freeze['files'][str(f.relative_to(R))]=sha(f)
 freeze['files']['data/requirements/originals/UR_I2_Rev4_2019.pdf']=sha(R/'data/requirements/originals/UR_I2_Rev4_2019.pdf')""")
text=text.replace("if not prep['base_ready']:freeze['files'][prep['scope_file']]=sha(STAGE/prep['scope_file'])", "freeze['files'][prep['scope_file']]=sha(STAGE/prep['scope_file'])")
text=text.replace("eval_lock=copy.deepcopy(load(R/original['evaluation_lock']))", "eval_lock=copy.deepcopy(load(OLD/original['evaluation_lock']));eval_lock['files']={name:sha(R/name) for name in eval_lock['files']}")
text=text.replace("m=copy.deepcopy(load(R/original['manifests'][rid])) if prep['base_ready'] else copy.deepcopy(template)", "m=copy.deepcopy(template)")
text=text.replace("source_code_or_prompt_edits=False", "workflow_and_prompts_unchanged=True,source_selection_software_and_representation_metadata_revision=1")
text=text.replace("['expanded_n8.py','evaluate_expanded_saved.py','assess.py','finalize_selection.py','build_stage.py','launch.zsh','evaluate.zsh','verify_adapter.py','verify_tier_report.py']", "['expanded_n8.py','evaluate_expanded_saved.py','assess_final.py','verify_capacity.py','build_stage.py','launch.zsh','evaluate.zsh','verify_adapter.py','verify_tier_report.py','SOURCE_RESOLUTION_REPORT.txt','FINAL_READINESS.json','REPRESENTATION_CHANGE_LEDGER.json','QUALIFIED_OWNER_RESOLUTION.json','SHARED_OWNER_RECOVERY.json','CONTROLLED_REPRESENTATION_RECOVERY.json','SELECTOR_VERIFICATION.json','GENERATION_PACKET_VERIFICATION.json']")
text=text.replace("No old model performance used.","No old model performance used. New explicit representation declarations are recorded separately from restored existing relationships; source/schema revision 1.")
text=text.replace("Expansion of the retained", "Source/schema resolution of the retained")
text=text.replace("No automatic accuracy-seeking rerun.", "No automatic accuracy-seeking rerun. Isolated source/schema revision; prior 73 profile and historical results unchanged.")
(W/'build_stage.py').write_text(text)
