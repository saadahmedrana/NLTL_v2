from pathlib import Path
W=Path(__file__).resolve().parent;p=W/'project/src/nltlv2/source_context.py';t=p.read_text()
a=" hits=find(folded,positions,term)\n if len(hits)==1:return hits,'COMPLETE_WORDING_CASE_APOSTROPHE_TERMINAL_PUNCTUATION'"
b=""" hits=find(folded,positions,term)
 # Removing a sentence-final delimiter must not turn an excerpt into a
 # prefix match of a longer word or an incomplete continuing sentence.
 if record.get('text','').rstrip().endswith(('.', ';', ':')):
  hits=[(lo,hi) for lo,hi in hits if hi==len(text) or re.match(r'\\s*[.;:](?:\\s|$)',text[hi:])]
 else:hits=[(lo,hi) for lo,hi in hits if hi==len(text) or not text[hi].isalnum()]
 if len(hits)==1:return hits,'COMPLETE_WORDING_CASE_APOSTROPHE_TERMINAL_PUNCTUATION'"""
assert a in t;p.write_text(t.replace(a,b))
p=W/'project/tests/test_source_resolution_selector.py'
p.write_text(p.read_text()+'''
 def test_typography_anchor_does_not_match_a_longer_word_prefix(self):
  text='A rule mentions recordkeeping.\\nOther retained material.\\n';body,m=self.run_selection(text,'A rule mentions record.','UNKNOWN');self.assertEqual(body,text);self.assertIsNotNone(m['fallback'])
 def test_typography_anchor_does_not_drop_a_continuing_condition(self):
  text='ships shall record the declaration when the condition applies;\\nOther retained material.\\n';body,m=self.run_selection(text,'Ships shall record the declaration.','UNKNOWN');self.assertEqual(body,text);self.assertIsNotNone(m['fallback'])
''')
