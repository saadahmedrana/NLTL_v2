from pathlib import Path
p=Path(__file__).parent/'stage'
f=p/'src/nltlv2/review_protocol.py';s=f.read_text().replace('binary=False):','binary=False,interface=None):',1)
s=s.replace(" ref={'anyOf':[text,obj(dict(id=text,", " evidence_id={'type':'string','enum':interface['evidence_ids']} if interface else text\n ref={'anyOf':[evidence_id,obj(dict(id=evidence_id,",1)
s=s.replace(" operand=obj(dict(property=", " if interface:\n  location['properties']['unit']={'type':'string','enum':['lines']}\n  for k in ['start','end']:location['properties'][k].update(minimum=1,maximum=interface['code_lines'])\n operand=obj(dict(property=",1)
s=s.replace(" if findings:issue['properties']", " if interface:\n  issue['properties']['kind']={'type':'string','enum':['REGULATORY']}\n  issue['properties'].pop('operands',None)\n if findings:issue['properties']",1)
s=s.replace(" question=obj(dict(missing=", " if interface:\n  technical_props=dict(kind={'type':'string','enum':['TECHNICAL']},finding={'type':'string','enum':interface['technical_ids']},description=text)\n  if not final:technical_props['suggestion']=text\n  technical=obj(technical_props)\n  issue={'anyOf':[technical,issue]} if interface['technical_ids'] else issue\n question=obj(dict(missing=",1)
s=s.replace(" if binary:\n  schema['description']", " if interface:\n  schema['description']+=' Technical feedback uses kind=TECHNICAL, finding=one supplied F ID, description, and suggestion for ordinary review (no suggestion for final assessment). Software binds the exact existing diagnostic, candidate hash and checker location; never invent or repeat E evidence or a code range for that form. Regulatory feedback uses kind=REGULATORY, supplied E evidence, inclusive one-based LINE locations, description and ordinary suggestion. Evidence values must be IDs from the supplied enum, never diagnostic sentences. Do not emit structured operand proposals. Existing diagnostics establish technical observations, not regulatory correctness or correctness of your suggested fix.'\n if binary:\n  schema['description']",1)
# Better diagnostics for discriminated issue variants, not selection of an easier validator.
s=s.replace("  for branch,branch_errors in zip(schema['anyOf'],variants):", "  if isinstance(value,dict) and 'kind' in value:\n   for branch,branch_errors in zip(schema['anyOf'],variants):\n    if value['kind'] in branch.get('properties',{}).get('kind',{}).get('enum',[]):return branch_errors\n  for branch,branch_errors in zip(schema['anyOf'],variants):",1)
s=s.replace(" if kind=='integer' and value<schema.get('minimum',value):error('REVIEW_FIELD_BOUND','Declared numeric bounds')", " if kind=='integer' and (value<schema.get('minimum',value) or value>schema.get('maximum',value)):error('REVIEW_FIELD_BOUND','Declared numeric bounds')",1)
s+='''

def interface_options(body):
 """Compile only supplied identifiers/observations into the response contract."""
 if not body or body.get('review_interface')!='diagnostic_refs_v1':return None
 bykey={f['finding_key']:f for f in body.get('deterministic_findings',[])}
 eligible=[alias for alias,key in body.get('finding_aliases',{}).items() if key in bykey and bykey[key].get('confirmed') and bykey[key].get('blocking') and bykey[key]['category']!='UNRESOLVED_CONTEXT']
 return dict(evidence_ids=[e['evidence_id'] for e in body['evidence_catalog']['entries']],technical_ids=eligible,code_lines=max(1,len(body['full_candidate'].splitlines())))
'''
f.write_text(s)
f=p/'src/nltlv2/iterative.py';s=f.read_text().replace('from .review_protocol import reviewer_schema','from .review_protocol import reviewer_schema,interface_options',1)
s=s.replace(" if r.cfg.get('review_routing'):body", " if r.cfg.get('review_interface'):\n  body['review_interface']=r.cfg['review_interface']\n  options=interface_options(body)\n  body['technical_finding_options']=[dict(id=a,category=f['category'],message=f['message'],location=f['location'],diagnostic=f['diagnostic'],candidate_version=c.version,candidate_sha256=c.sha256) for a in options['technical_ids'] for f in body['deterministic_findings'] if f['finding_key']==body['finding_aliases'][a]]\n if r.cfg.get('review_routing'):body",1)
s=s.replace("body['role']!='final_approval')", "body['role']!='final_approval',interface=interface_options(body))",1)
f.write_text(s)
f=p/'src/nltlv2/requests.py';s=f.read_text().replace("  if body.get('review_routing'):out", "  if body.get('review_interface'):\n   out['review_interface']=body['review_interface'];out['technical_finding_options']=body['technical_finding_options']\n  if body.get('review_routing'):out",1)
s=s.replace("location='semantic reviewer excerpt' if x.get('candidate_excerpt')", "location=x.get('technical_finding_location') or ('semantic reviewer excerpt' if x.get('candidate_excerpt')",1)
s=s.replace("else 'semantic reviewer insertion context: '+str(x.get('insertion_context','')),confirmed=False", "else 'semantic reviewer insertion context: '+str(x.get('insertion_context',''))),confirmed=False",1)
f.write_text(s)
f=p/'src/nltlv2/review_validation.py';s=f.read_text().replace('from .review_protocol import contract_shape_errors,reviewer_schema','from .review_protocol import contract_shape_errors,reviewer_schema,interface_options',1)
s=s.replace('conflicts=conflict_map,binary=binary)', 'conflicts=conflict_map,binary=binary,interface=interface_options(request_body))',1)
s=s.replace("  path='$.issues['+str(i)+']';refs=references(item['evidence'],path+'.evidence');loc,exact=location(item['location'],path+'.location')", """  path='$.issues['+str(i)+']'
  if interface_options(request_body) and item['kind']=='TECHNICAL':
   alias=item['finding'];key=finding_map[alias]
   technical=next(f for f in request_body['deterministic_findings'] if f['finding_key']==key)
   diagnostic=next(e for e in catalog['entries'] if e['kind']=='TECHNICAL_DIAGNOSTIC')
   refs=references([diagnostic['evidence_id']],path+'.finding')
   exact=technical['excerpt'] if technical.get('excerpt') and technical['excerpt'] in c.code else ''
   loc=None
  else:
   refs=references(item['evidence'],path+'.evidence');loc,exact=location(item['location'],path+'.location')""",1)
s=s.replace("operands=operands,addresses=item.get('addresses',[]),addressed_finding_keys=[finding_map[a] for a in item.get('addresses',[])]))", "operands=operands,addresses=[item['finding']] if 'finding' in item else item.get('addresses',[]),addressed_finding_keys=[finding_map[a] for a in ([item['finding']] if 'finding' in item else item.get('addresses',[]))],technical_finding_location=technical['location'] if 'finding' in item else None))",1)
f.write_text(s)
f=p/'src/nltlv2/runner.py';s=f.read_text().replace("feedback=dict(rejected_response=response['text'],", "feedback=dict(preserve_valid_fields=True,rejected_response=response['text'],",1)
s=s.replace("    if self.contract_version==4:feedback.pop", "    if self.cfg.get('review_interface')=='diagnostic_refs_v1':\n     feedback['instruction']+=' Preserve already-valid fields, particularly evidence IDs. TECHNICAL issues must use finding=<supplied F ID>, description and ordinary suggestion; omit evidence/location for that form. REGULATORY issues use supplied E IDs and one-based inclusive LINE ranges only. Never replace an ID with a diagnostic sentence.'\n     feedback['technical_finding_options']=body.get('technical_finding_options',[])\n    if self.contract_version==4:feedback.pop",1);f.write_text(s)
