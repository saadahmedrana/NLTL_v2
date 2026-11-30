from pathlib import Path
p=Path(__file__).resolve().parent/'project/src/nltlv2/source_context.py';s=p.read_text()
helper='''def typography_positions(text):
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
 if len(hits)==1:return hits,'COMPLETE_WORDING_CASE_APOSTROPHE_TERMINAL_PUNCTUATION'
 if len(hits)>1:return hits,'AMBIGUOUS_TYPOGRAPHIC_EXCERPT_RETAIN_FULL'
 # Clause headings are source identifiers, not model answers. Use only an
 # unambiguous substantive heading in the pinned document, keeping its full
 # section and all existing parent/scope/reference expansion. Note identifiers
 # cannot safely be reduced to a heading prefix.
 clause=record.get('clause','')
 if re.search(r'(?i)\\b(?:note|footnote|NB)(?:\\d|\\b)',clause):return [],'NO_UNAMBIGUOUS_SOURCE_ANCHOR'
 match=re.search(r'(?i)(?:[A-Z]\\d+\\.)?\\d+(?:\\.\\d+)+',clause)
 if match:
  key=match.group();pieces=key.split('.')
  for n in range(len(pieces),1,-1):
   prefix='.'.join(pieces[:n]);candidates=[part for part in parts if not contents_entry(part) and part['id'].casefold()==prefix.casefold()]
   if len(candidates)>1:return [],'AMBIGUOUS_CLAUSE_HEADING_RETAIN_FULL'
   if len(candidates)==1:
    part=candidates[0];return [(part['start'],part['end'])],'UNIQUE_COMPLETE_CITED_CLAUSE_SECTION'
 return [],'NO_UNAMBIGUOUS_SOURCE_ANCHOR'

'''
start=s.index(" text=document['text'];parts=sections(text);norm,offsets=normalized_positions(text);")
end=s.index(' selected=set();',start)
s=s[:start]+" text=document['text'];parts=sections(text);hits,anchor_method=source_anchor(text,record,parts)\n"+s[end:]
s=s.replace('def select_document(document,record,*,supporting=False):',helper+'def select_document(document,record,*,supporting=False):')
s=s.replace(r'\d+(?:\.\d+)*|[A-Z])\b',r'\d+(?:[.\-]\d+)*|[A-Z])\b')
s=s.replace("manifest=dict(file=document['file'],", "manifest=dict(anchor_method=anchor_method,file=document['file'],")
s=s.replace("policy='exact anchor, parent/actual scope/definitions headings (not TOC or definition tables), explicit references; no character/token truncation'", "policy='Unique complete excerpt (exact or typographic) or complete cited clause heading; full original sections, parents, actual scope/definitions and explicit references including hyphenated table IDs. Ambiguity retains full source; no character/token truncation.'")
compile(s,str(p),'exec');p.write_text(s);print('Patched isolated source selector only.')
