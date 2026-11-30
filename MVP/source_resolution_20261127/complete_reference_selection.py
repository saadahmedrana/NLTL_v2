from pathlib import Path
import hashlib,json
W=Path(__file__).resolve().parent;p=W/'project/src/nltlv2/source_context.py';s=p.read_text();(W/'PRE_REFERENCE_FIX_SELECTOR_SHA.json').write_text(json.dumps(dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),reason='Readiness process started with this selector; final actual packet budgets are recomputed after the complete reference fix.'),indent=2)+'\n')
needle='def select_document(document,record,*,supporting=False):'
helper='''def complete_section_indices(parts,index):
 """Numbered clause subtrees; table captions within the clause stay included."""
 out=[index];key=parts[index]['id']
 if not re.fullmatch(r'(?:[A-Z]\\d+\\.)?\\d+(?:-\\d+)?(?:\\.\\d+)*',key):return out
 for j in range(index+1,len(parts)):
  if parts[j]['id'].casefold().startswith(key.casefold()+'.') or re.match(r'(?i)^TABLE\\b',parts[j]['id']):out.append(j)
  else:break
 return out

'''
s=s.replace(needle,helper+needle)
s=s.replace("for j in candidates:add(j,'EXPLICIT_REFERENCE')", "for j in candidates:\n       for k in complete_section_indices(parts,j):add(k,'EXPLICIT_REFERENCE_COMPLETE_SUBTREE')")
needle="   if old==selected:break"
replacement='''    # Bare qualified local references (e.g. I2.4.2) name this document's
    # indexed clauses. Do not equate an explicitly named UR/edition with the
    # retained edition; those remain in the existing unresolved-reference path.
    for match in re.finditer(r'\\b[A-Z]\\d+(?:\\.\\d+)+',body):
     if re.search(r'(?i)\\bUR\\s*$',body[:match.start()]):continue
     key=match.group();local=[j for j,p in enumerate(parts) if not contents_entry(p) and p['id']==key]
     for j in local:
      for k in complete_section_indices(parts,j):add(k,'QUALIFIED_LOCAL_REFERENCE_COMPLETE_SUBTREE')
     if len(local)>1:
      note=dict(kind='clause',key=key,reason='Ambiguous qualified local reference; complete matching sections retained for review')
      if note not in unresolved:unresolved.append(note)
   if old==selected:break'''
assert needle in s;s=s.replace(needle,replacement)
compile(s,str(p),'exec');p.write_text(s);print('Completed local-reference/subtree selection in isolated revision.')
