"""Conservative deterministic document selection; no regulatory answers or case data."""
import re,hashlib

def digest(text):return hashlib.sha256(text.encode()).hexdigest()
def normalized_positions(text):
 chars=[];offsets=[]
 for m in re.finditer(r'\S+|\s+',text):
  if m.group().isspace():chars.append(' ');offsets.append(m.start())
  else:chars.extend(m.group());offsets.extend(range(m.start(),m.end()))
 return ''.join(chars),offsets

def sections(text):
 starts=[]
 pattern=re.compile(r'^\s*(?:(I\d+(?:\.\d+)+|\d+(?:-\d+)?(?:\.\d+)+(?:\.)?)\s+|((?:CHAPTER|PART|INTRODUCTION|ANNEX|APPENDIX|TABLE)\b[^\n]*)|([0-9]+)\s+([A-Z][A-Za-z ,/–—-]{2,90})\s*$)',re.I)
 at=0
 for line in text.splitlines(True):
  m=pattern.match(line)
  inline=re.search(r'(?:^|\s{2,})([A-Z]\d+(?:\.\d+)+)\s+',line)
  if inline and (not m or inline.group(1) not in line[:m.end()]):
   starts.append(dict(id=inline.group(1),start=at,title=line.strip()));at+=len(line);continue
  if m:
   key=(m.group(1) or m.group(2) or m.group(3)).rstrip('.');title=line.strip()
   # Numbered list rows are conservatively selectable chunks, not asserted legal hierarchy.
   starts.append(dict(id=key,start=at,title=title))
  at+=len(line)
 if not starts or starts[0]['start']>0:starts.insert(0,dict(id='PREAMBLE',start=0,title='Document preamble'))
 for i,s in enumerate(starts):s['end']=starts[i+1]['start'] if i+1<len(starts) else len(text)
 return starts

def contents_entry(part):
 return bool(re.search(r'\.{3,}\s*\d+\s*$|\s{2,}\d+\s*$',part['title']))
def scope_heading(part):
 # Preserve the existing conservative scope vocabulary. Exclude only demonstrated
 # TOC and table-caption false positives, not unfamiliar substantive headings.
 heading=part['title']
 return not contents_entry(part) and not re.match(r'(?i)^TABLE\b',heading) and len(heading)<180 and bool(re.search(r'(?i)\b(definitions?|applicability|application|scope|general requirements|general principles)\b',heading))

def typography_positions(text):
 # Matching aid only: source fragments, mathematics and IRIs are never rewritten.
 chars=[];offsets=[];space=False
 for i,char in enumerate(text):
  if char.isspace():
   if not space:chars.append(' ');offsets.append(i)
   space=True;continue
  space=False
  for c in char.replace('’',"'").replace('‘',"'").casefold():chars.append(c);offsets.append(i)
 return ''.join(chars),offsets

def source_anchor(text,record,parts):
 norm,offsets=normalized_positions(text);needle=' '.join(record.get('text','').split())
 def find(haystack,positions,term):
  hits=[];at=0
  while term:
   at=haystack.find(term,at)
   if at<0:break
   hits.append((positions[at],positions[at+len(term)-1]+1));at+=len(term)
  return hits
 hits=find(norm,offsets,needle)
 if len(hits)==1:return hits,'EXACT_COMPLETE_EXCERPT'
 if len(hits)>1:return hits,'AMBIGUOUS_EXACT_EXCERPT_RETAIN_FULL'
 # A change of capitalization or sentence-final delimiter does not justify
 # sending an unrelated whole book. Match complete wording; emit original bytes.
 folded,positions=typography_positions(text);term=typography_positions(record.get('text',''))[0].strip().rstrip('.;:')
 hits=find(folded,positions,term)
 # Removing a sentence-final delimiter must not turn an excerpt into a
 # prefix match of a longer word or an incomplete continuing sentence.
 if record.get('text','').rstrip().endswith(('.', ';', ':')):
  hits=[(lo,hi) for lo,hi in hits if hi==len(text) or re.match(r'\s*[.;:](?:\s|$)',text[hi:])]
 else:hits=[(lo,hi) for lo,hi in hits if hi==len(text) or not text[hi].isalnum()]
 if len(hits)==1:return hits,'COMPLETE_WORDING_CASE_APOSTROPHE_TERMINAL_PUNCTUATION'
 if len(hits)>1:return hits,'AMBIGUOUS_TYPOGRAPHIC_EXCERPT_RETAIN_FULL'
 # Clause headings are source identifiers, not model answers. Use only an
 # unambiguous substantive heading in the pinned document, keeping its full
 # section and all existing parent/scope/reference expansion. Note identifiers
 # cannot safely be reduced to a heading prefix.
 clause=record.get('clause','')
 if re.search(r'(?i)\b(?:note|footnote|NB)(?:\d|\b)',clause):return [],'NO_UNAMBIGUOUS_SOURCE_ANCHOR'
 matches=list(re.finditer(r'(?i)(?:[A-Z]\d+\.)?\d+(?:-\d+)?(?:\.\d+)+',clause))
 if matches:
  key=matches[0].group();pieces=key.split('.')
  if len(matches)>1:
   other=matches[-1].group().split('.');pieces=pieces[:next((i for i,(a,b) in enumerate(zip(pieces,other)) if a!=b),min(len(pieces),len(other)))]
  elif re.search(r'-\.\d+',clause):pieces=pieces[:-1]
  for n in range(len(pieces),1,-1):
   prefix='.'.join(pieces[:n]);candidates=[part for part in parts if not contents_entry(part) and part['id'].casefold()==prefix.casefold()]
   if len(candidates)>1:return [],'AMBIGUOUS_CLAUSE_HEADING_RETAIN_FULL'
   if len(candidates)==1:
    part=candidates[0];end=part['end'];at=parts.index(part)
    for following in parts[at+1:]:
     if following['id'].casefold().startswith(prefix.casefold()+'.') or re.match(r'(?i)^TABLE\b',following['id']):end=following['end']
     else:break
    return [(part['start'],end)],'UNIQUE_COMPLETE_CITED_CLAUSE_SUBTREE'
 return [],'NO_UNAMBIGUOUS_SOURCE_ANCHOR'

def complete_section_indices(parts,index):
 """Numbered clause subtrees; table captions within the clause stay included."""
 out=[index];key=parts[index]['id']
 if not re.fullmatch(r'(?:[A-Z]\d+\.)?\d+(?:-\d+)?(?:\.\d+)*',key):return out
 for j in range(index+1,len(parts)):
  if parts[j]['id'].casefold().startswith(key.casefold()+'.') or re.match(r'(?i)^TABLE\b',parts[j]['id']):out.append(j)
  else:break
 return out

def select_document(document,record,*,supporting=False):
 text=document['text'];parts=sections(text);hits,anchor_method=source_anchor(text,record,parts)
 selected=set();reasons={};unresolved=[]
 if anchor_method=='UNIQUE_COMPLETE_CITED_CLAUSE_SUBTREE':unresolved.append(dict(kind='SOURCE_WORDING_RECONCILIATION',reason='Requirement wording did not exactly match the retained source. The complete unambiguous cited clause/subtree is supplied verbatim; review source wording rather than assuming the summary is equivalent.'))
 def add(i,why):selected.add(i);reasons.setdefault(i,[]).append(why)
 if supporting or len(hits)!=1:
  # Do not silently pick a repeated clause number or truncate an unlocatable source.
  for i in range(len(parts)):add(i,'FULL_DOCUMENT_SUPPORTING_OR_ANCHOR_NOT_UNIQUE')
  fallback='Supporting source retained in full' if supporting else 'Excerpt anchor absent or ambiguous; full source retained'
 else:
  fallback=None;lo,hi=hits[0]
  anchors=[i for i,s in enumerate(parts) if s['start']<hi and s['end']>lo]
  for i in anchors:add(i,'EXACT_EXCERPT_SECTION')
  add(0,'DOCUMENT_PREAMBLE')
  for i in anchors:
   key=parts[i]['id'];prefixes=['.'.join(key.split('.')[:n]) for n in range(1,len(key.split('.')))]
   for prefix in prefixes:
    candidates=[j for j,p in enumerate(parts[:i+1]) if p['id']==prefix]
    if candidates:add(candidates[-1],'NUMBERED_PARENT_CONTEXT')
   # Keep the nearest named part/chapter introduction, without pulling unrelated chapters.
   named=[j for j,p in enumerate(parts[:i+1]) if re.match(r'(?i)^(CHAPTER|PART|INTRODUCTION)',p['id'])]
   if named:add(named[-1],'NEAREST_NAMED_SCOPE')
  # Preserve scope/application/definition sections and their numbered descendants.
  for j,p in enumerate(parts):
   heading=p['title']
   if scope_heading(p):
    add(j,'SOURCE_SCOPE_OR_DEFINITIONS')
    for k in range(j+1,len(parts)):
     if parts[k]['id'].startswith(p['id']+'.'):add(k,'DEFINITION_OR_SCOPE_DESCENDANT')
     else:break
  # Follow explicit local references to a fixed point; ambiguous targets retained, flagged.
  while True:
   old=set(selected)
   for i in sorted(old):
    if contents_entry(parts[i]):continue
    body=text[parts[i]['start']:parts[i]['end']]
    for kind,key in re.findall(r'(?i)\b(section|paragraph|clause|chapter|table|annex|appendix)\s+((?:I\d+\.)?\d+(?:[.\-]\d+)*|[A-Z])\b',body):
     # External legal citations are not resolved by matching this document's section number.
     external=bool(re.search(r'(?i)\b'+re.escape(kind)+r'\s+'+re.escape(key)+r'\s+of\s+(?:the\s+)?(?:Act|Convention|Code|Regulation|UR)\b',body))
     candidates=[] if external else [j for j,p in enumerate(parts) if not contents_entry(p) and (p['id'].lower() in [key.lower(),(kind+' '+key).lower()] or re.match(r'(?i)^'+re.escape(kind)+r'\s+'+re.escape(key)+r'\b',p['title']))]
     if not candidates:
      note=dict(kind=kind,key=key,reason='External citation or local target not uniquely indexed; completeness requires review')
      if note not in unresolved:unresolved.append(note)
     else:
      if len(candidates)>1:
       note=dict(kind=kind,key=key,reason='Multiple matching references retained; scope needs review')
       if note not in unresolved:unresolved.append(note)
      for j in candidates:
       for k in complete_section_indices(parts,j):add(k,'EXPLICIT_REFERENCE_COMPLETE_SUBTREE')
    # Bare qualified local references (e.g. I2.4.2) name this document's
    # indexed clauses. Do not equate an explicitly named UR/edition with the
    # retained edition; those remain in the existing unresolved-reference path.
    for match in re.finditer(r'\b[A-Z]\d+(?:\.\d+)+',body):
     if re.search(r'(?i)\bUR\s*$',body[:match.start()]):continue
     key=match.group();local=[j for j,p in enumerate(parts) if not contents_entry(p) and p['id']==key]
     for j in local:
      for k in complete_section_indices(parts,j):add(k,'QUALIFIED_LOCAL_REFERENCE_COMPLETE_SUBTREE')
     if len(local)>1:
      note=dict(kind='clause',key=key,reason='Ambiguous qualified local reference; complete matching sections retained for review')
      if note not in unresolved:unresolved.append(note)
   if old==selected:break
 for reference in references(text):
  if any(not contents_entry(parts[i]) and parts[i]['start']<=reference['start']<parts[i]['end'] for i in selected):
   unresolved.append(dict(kind='CROSS_DOCUMENT_REFERENCE',reference=reference,reason='Dependency detected; bounded resolver must check availability, provenance and edition'))
 # Merge adjacent selected ranges while retaining exact original characters and offsets.
 ranges=[]
 for i in sorted(selected):
  s=parts[i]
  if ranges and ranges[-1]['end']==s['start']:ranges[-1]['end']=s['end'];ranges[-1]['section_ids'].append(s['id'])
  else:ranges.append(dict(start=s['start'],end=s['end'],section_ids=[s['id']]))
 docs=[]
 for span in ranges:
  body=text[span['start']:span['end']];docs.append(dict(document,file=document['file'],text=body,selection=dict(**span,sha256=digest(body))))
 manifest=dict(anchor_method=anchor_method,file=document['file'],document_sha256=document['sha256'],policy='Unique complete excerpt (exact or typographic) or complete cited clause heading; full original sections, parents, actual scope/definitions and explicit references including hyphenated table IDs. Ambiguity retains full source; no character/token truncation.',fallback=fallback,unresolved_references=unresolved,sections=[dict(p,included=i in selected,reasons=reasons.get(i,[]),sha256=digest(text[p['start']:p['end']])) for i,p in enumerate(parts)],original_characters=len(text),included_characters=sum(len(d['text']) for d in docs))
 return docs,manifest

def retrieve(project,file,document_sha256,start,end):
 raw=project.path(file).read_bytes();text=raw.decode('utf-8');assert hashlib.sha256(raw).hexdigest()==document_sha256,'SOURCE_DOCUMENT_HASH_MISMATCH'
 if not 0<=start<end<=len(text):raise ValueError('INVALID_SOURCE_SPAN')
 return dict(file=file,document_sha256=document_sha256,start=start,end=end,text=text[start:end],sha256=digest(text[start:end]))


def references(text):
 """Document identifiers, not regulatory interpretations; offsets preserve exact citation."""
 out=[]
 pattern=r'\bUR\s+([A-Z]\s*\d+)(?:\.(\d+(?:\.\d+)*))?(?:\s*[,;(]?\s*Rev\.?\s*(\d+))?'
 for m in re.finditer(pattern,text,re.I):out.append(dict(document_id='UR '+re.sub(r'\s+','',m.group(1)).upper(),section=(re.sub(r'\s+','',m.group(1)).upper()+'.'+m.group(2)) if m.group(2) else None,revision=int(m.group(3)) if m.group(3) else None,quote=m.group(),start=m.start(),end=m.end()))
 for m in re.finditer(r'(?<![\w])([A-Z]\d+)\.(\d+(?:\.\d+)*)',text):
  if any(r['start']<=m.start()<r['end'] for r in out):continue
  prefix=text[text.rfind('\n',0,m.start())+1:m.start()]
  if not prefix.strip() or re.fullmatch(r'\s*(?:\([^)]*\)|[A-Za-z]+\s+\d{4}\)|\d{4}\))\s*',prefix):continue
  # PDF extraction can flatten exponents into tokens such as F0.56. On an
  # equation line followed by a multiplication/arithmetic operator, this is
  # not evidence for a bare document/section citation. Explicit UR references
  # were handled above; genuine citation cues still preserve the reference.
  if '=' in prefix and re.match(r'\s*[·⋅ꞏ*/+−^]',text[m.end():]) and not re.search(r'(?i)\b(?:UR|see|section|paragraph|clause|in|to|from|per|under|using)\s*\(?\s*$',prefix):continue
  out.append(dict(document_id='UR '+m.group(1),section=m.group(1)+'.'+m.group(2),revision=None,quote=m.group(),start=m.start(),end=m.end()))
 for m in re.finditer(r'\(PR\)\s*(?:No\.?\s*)?(\d+)',text,re.I):out.append(dict(document_id='PR '+m.group(1),section=None,revision=None,quote=m.group(),start=m.start(),end=m.end()))
 return out
