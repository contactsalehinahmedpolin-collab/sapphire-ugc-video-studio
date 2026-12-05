"""Conservative pre-spend gate, adapted from the existing studio's rule set.
This is a text filter, never legal clearance or verification of generated pixels.
"""
import re
import unicodedata
from .models import CTAS, NEUTRAL_HOOKS, DISCLOSURE

RULES = [
    ('medical', r'\b(?:cur(?:e[sd]?|ing)|treat\w*|heal\w*|prevent\w*|diagnos\w*|therap\w*)\b'),
    ('disease', r'\b(?:cancer|diabet\w*|arthritis|depression|anxiety|hypertension|alzheimer\w*|erectile\s+dysfunction|disease\w*|insomnia|adhd|covid|infection\w*|inflammation|blood\s+pressure)\b'),
    ('guarantee', r'\b(?:guarantee\w*|miracle\w*|instant\w*|fda\s*approved|clinically\s*proven)\b|100\s*%'),
    ('testimonial', r'\b(?:testimonial\w*|customer\s+review\w*|verified\s+buyer|i\s+(?:used|tried|lost|feel|felt)|my\s+(?:results|life)|doctor\s+recommended)\b'),
    ('before_after', r'\bbefore\b.{0,60}\bafter\b|\b(?:transformation|weight\s*loss|lose\s+\d+)\b'),
]


def normalize(text):
    value = unicodedata.normalize('NFKC', text).casefold()
    value = ''.join(c for c in value if unicodedata.category(c) != 'Cf')
    return re.sub(r'\s+', ' ', value).strip()


def scan(text):
    value = normalize(text)
    return [{'rule': name, 'match': m.group()} for name, pattern in RULES for m in re.finditer(pattern, value)]


def audit(product, matrix, template):
    violations = []
    # Approval is necessary but cannot override prohibited claim categories.
    for text in [product.name, *product.approved_claims]:
        violations.extend(dict(v, location='product') for v in scan(text))
    for claim in product.approved_claims:
        if not re.match(r'^(helps support|supports|may promote|designed to help support|formulated to support)\b', normalize(claim)):
            violations.append({'rule': 'support_language', 'location': 'approved_claims'})
    allowed = {normalize(v) for v in [*NEUTRAL_HOOKS, *CTAS, *product.approved_claims]}
    for text in [*matrix.hooks, *matrix.ctas, *matrix.angles]:
        violations.extend(dict(v, location='matrix') for v in scan(text))
        if normalize(text) not in allowed:
            violations.append({'rule': 'unapproved_copy', 'location': 'matrix', 'match': text})
    if any(v not in product.approved_claims for v in matrix.angles):
        violations.append({'rule': 'unapproved_angle', 'location': 'matrix'})
    # Reference transcripts are evidence only; visual prompts must still be safe.
    for text in [s.visual for s in template.scenes] + [a.description for a in matrix.avatars]:
        violations.extend(dict(v, location='visual_direction') for v in scan(text))
    return {'text_gate_passed': not violations, 'violations': violations,
            'ai_disclosure': DISCLOSURE, 'publish_ready': False,
            'human_review_required': ['Generated visuals and voice', 'Packaging label and assets',
                                      'Claim substantiation', 'Current destination platform policies'],
            'limitations': 'Rule-based text gate; cannot prove legal compliance or inspect visual claims.'}
