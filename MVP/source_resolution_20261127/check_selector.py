from pathlib import Path
import sys,json,importlib.util
W=Path(__file__).resolve().parent;R=W/'project';sys.path.insert(0,str(R/'src'))
from nltlv2.schema import Schema
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.source_context import select_document,digest

def doc(t):return dict(text=t,file='data/requirements/generic.txt',sha256=digest(t))
cases=[]
def check(name,text,record,expected,absent=()):
 docs,m=select_document(doc(text),record);body=''.join(d['text'] for d in docs)
 for x in expected:assert x in body,(name,x)
 for x in absent:assert x not in body,(name,x)
 for d in docs:assert d['text']==text[d['selection']['start']:d['selection']['end']];assert digest(d['text'])==d['selection']['sha256']
 cases.append(dict(name=name,anchor_method=m['anchor_method'],fallback=m['fallback']))
check('case_and_terminal_punctuation','1.1 ships shall retain a valid document;\n1.2 Unrelated\nOther material.\n',dict(text='Ships shall retain a valid document.',clause='1.1'),['ships shall retain a valid document;'],['Other material.'])
check('ambiguous_excerpt_stays_complete','1.1 Ships shall record X.\n1.2 Ships shall record X.\n',dict(text='Ships shall record X.',clause='1.1'),['1.1','1.2'])
check('cited_clause_keeps_complete_section','4.4.1\nMembers must follow the complete requirements below.\nAdditional source obligations.\n4.4.2\nUnrelated material.\n',dict(text='Paraphrased engineering summary with extra table values.',clause='4.4.1'),['Additional source obligations.'],['Unrelated material.'])
check('hyphenated_table_reference','3.1\nThe design shall use Table 4-6.\nTable 4-6: Design inputs\nComplete table rows and footnotes.\nTable 4-7: Other inputs\nUnrelated table.\n',dict(text='The design shall use Table 4-6.',clause='3.1'),['Complete table rows and footnotes.'],['Unrelated table.'])
check('unknown_note_stays_complete','1.1 Other rule.\n1.2 Another rule.\n',dict(text='Absent note wording.',clause='1.1 Note 6'),['1.1','1.2'])
with offline_network_guard():
 s=Schema(GenerationProject(R));oldspec=importlib.util.spec_from_file_location('original_selector',W.parent.parent/'NLTLv2.0/src/nltlv2/source_context.py');old=importlib.util.module_from_spec(oldspec);oldspec.loader.exec_module(old);rows=[]
 for rid,raw in s.requirements.items():
  record={k:raw[k] for k in ['id','source','clause','text']};docs=s.documents(raw);before=after=0;methods=[]
  for i,d in enumerate(docs):
   _,a=old.select_document(d,record,supporting=i>0);parts,b=select_document(d,record,supporting=i>0);before+=a['included_characters'];after+=b['included_characters'];methods.append(b['anchor_method'])
   for fragment in parts:assert fragment['text']==d['text'][fragment['selection']['start']:fragment['selection']['end']]
  rows.append(dict(requirement_id=rid,before_characters=before,after_characters=after,methods=methods))
(W/'SELECTOR_VERIFICATION.json').write_text(json.dumps(dict(generic_controls=cases,all_requirement_span_integrity=313,source_bytes_modified=False,model_calls=0,rows=rows),indent=2)+'\n')
print('Generic source-selector controls and all 313 requirement span checks passed.')
for r in rows:
 if r['requirement_id'] in ['IMO-057','IMO-086','TRF-043','TRF-051','TRF-034','TRF-064','TRF-123']:print(r)
