"""One preselected requirement; reuse the unchanged iterative lifecycle.
No inference except explicit launch. No forced errors, revisions or accuracy reruns.
"""
import iterative_smoke as lifecycle
lifecycle.AUDIT='outputs/audits/20261127_ITERATIVE_DIAGNOSTIC_TRF018_PLAIN_FEEDBACK_V1'
lifecycle.REQUIREMENTS=['TRF-018']
lifecycle.REASONS['TRF-018']='Approved source/schema/scope and frozen evaluation available; conditional numerical obligations with multiple applicability branches. Exposed development requirement; no diagnostic or historical candidate supplied to inference.'
if __name__=='__main__':lifecycle.main()
