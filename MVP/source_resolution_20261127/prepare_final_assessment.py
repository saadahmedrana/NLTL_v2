from pathlib import Path
W=Path(__file__).resolve().parent
source=(W/'assess_resolved.py').read_text()
source=source.replace("old_population=load(M/'expanded_n8_preparation_20261127/MIGRATION_ASSESSMENT.json');population={}","old_population=load(M/'expanded_n8_preparation_20261127/MIGRATION_ASSESSMENT.json');population={}")
needle="\ndef check_case(args):"
insert='''
# Reuse completed first-pass pure class populations under identical ontology,
# guard, RDF packages and original parse base. Never reuse scope approval or scores.
first=load(W/'RESOLVED_READINESS_PASS1.json')
assert first['population_cache']['ontology_sha256']==sha(R/'schema/Schema_for_NLTL.ttl')
assert first['population_cache']['guard_sha256']==sha(R/'src/nltlv2/admission.py')
assert first['population_cache']['packages']=={n:importlib.metadata.version(n) for n in ['rdflib','owlrl']}
for c in first['cases']:
 owner=first['prepared'][c['requirement_id']]['scope']['focus_set']['owner_class']
 population[(c['fixture_sha256'],owner,str(Path(c['source_fixture']).resolve()))]=c['binding']['admitted_nodes']
original_binding=load(OLD/'schema/representation_bindings.json')['requirements']

def connected_classes(binding,root):
 # Existing RDF associations can be joined in either direction in SPARQL.
 # This adds no inverse IRI, path, existence assertion or ownership inference.
 connected={root};changed=True
 while changed:
  changed=False
  for e in binding['model_paths']:
   for a,b in [(e['fromOwner'],e['toOwner']),(e['toOwner'],e['fromOwner'])]:
    if any(s.subtype(N[a],N[x]) or s.subtype(N[x],N[a]) for x in connected) and b not in connected:
     connected.add(b);changed=True
 return connected
'''
assert needle in source;source=source.replace(needle,insert+needle)
a="   unreachable=sorted(p for p in active if str(N[p]) in paths and not paths[str(N[p])])"
b="""   connected=connected_classes(b,root) if root else set()
   unreachable=sorted(p for p in active if p in b['owners'] and not any(s.subtype(N[b['owners'][p]],N[x]) or s.subtype(N[x],N[b['owners'][p]]) for x in connected))
   reverse_join=sorted(p for p in active if p in b['owners'] and str(N[p]) in paths and not paths[str(N[p])] and p not in unreachable)"""
assert a in source;source=source.replace(a,b)
source=source.replace("r=dict(requirement_id=rid,old_full_benchmark", "r=dict(association_join_diagnostics=dict(declared_association_reverse_join_may_be_needed=reverse_join,not_a_guarantee_of_correct_generated_query=True),warnings=[],requirement_id=rid,old_full_benchmark")
source=source.replace("temp=[];bad=[];present_unbound=set()", "temp=[];bad=[];present_unbound=set();placement_errors=[];added_owners={p:o for p,o in b['owners'].items() if p not in original_binding[rid]['owners']}")
needle="    for pred in set(g.predicates()):"
insert="""    for p,o in added_owners.items():
     subjects={str(n) for n in g.subjects(N[p],None)}
     if not subjects:continue
     if o==root:owned=set(item['binding']['admitted_nodes'])
     else:owned={str(n) for n in representation_graph(g,s.graph).subjects(RDF.type,N[o])}
     if subjects-owned:placement_errors.append(dict(case_id=item['case_id'],property=p,declared_owner=o,subjects_outside_owner=sorted(subjects-owned)))
"""
assert needle in source;source=source.replace(needle,insert+needle)
source=source.replace("   if bad:r['blockers']", "   if placement_errors:r['blockers'].append('NEW_DECLARED_OWNER_INPUT_PLACEMENT_CONFLICT');r['placement_errors']=placement_errors\n   if bad:r['blockers']")
source=source.replace("source_proof_sha256=sha(M/'expanded_n8_preparation_20261127/MIGRATION_ASSESSMENT.json')", "source_proof_sha256=sha(M/'expanded_n8_preparation_20261127/MIGRATION_ASSESSMENT.json'),first_pass_proof_sha256=sha(W/'RESOLVED_READINESS_PASS1.json')")
source=source.replace("W/'RESOLVED_READINESS.json'", "W/'RESOLVED_READINESS_FINAL.json'")
(W/'assess_final.py').write_text(source)
