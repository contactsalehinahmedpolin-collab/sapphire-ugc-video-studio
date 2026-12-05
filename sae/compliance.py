"""Conservative text gate v2. Approval is not substantiation or legal clearance."""
import re
import unicodedata
from scripts.supplement_compliance_gate import BANNED_CLAIMS
from .common import words
from .config import FDA_DISCLAIMER, AI_DISCLOSURE

DISEASE = re.compile(r'\b(?:cancer|diabet\w*|arthritis|depression|anxiety|hypertension|disease\w*|insomnia|adhd|alzheimer\w*|erectile\s+dysfunction|covid|infection\w*|osteoporosis|cholesterol|blood\s+pressure)\b', re.I)
RESULT = re.compile(r"\b(?:i\s+(?:lost|gained|cured|recovered|felt|feel|used|tried)|my\s+(?:results|symptoms|recovery)|cured\s+my|verified\s+buyer|customer\s+(?:review|testimonial)|doctor\s+recommended)\b", re.I)
VISUAL = re.compile(r'\bbefore\b.{0,70}\bafter\b|\b(?:transformation|miracle|guarantee\w*)\b', re.I)
STRUCTURE = re.compile(r'\b(?:support\w*|promote\w*|maintain\w*|boost\w*|improv\w*)\b', re.I)


def norm(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    return ' '.join(''.join(c for c in text if unicodedata.category(c) != 'Cf').split())


def scan(text, banned_words=()):
    value = norm(text)
    issues = []
    for pattern, reason in BANNED_CLAIMS:
        if pattern.search(value):
            issues.append(reason)
    if re.search(r'\b(?:curing|healing|preventing|treated|treating)\b', value):
        issues.append('Medical treatment/cure language')
    if DISEASE.search(value):
        issues.append('Disease or medical-condition language')
    if VISUAL.search(value):
        issues.append('Before/after or exaggerated outcome framing')
    for word in banned_words:
        if re.search(r'(?<!\w)' + re.escape(norm(word)) + r'(?!\w)', value):
            issues.append('Brand banned word')
    return issues


def allowed_claims(kit):
    values = list(kit['approved_claims'])
    # Paraphrases need explicit human mapping; similarity is not evidence of equivalence.
    for alias in kit.get('claim_paraphrases', []):
        if alias.get('source') in kit['approved_claims'] and isinstance(alias.get('approved_text'), str):
            values.append(alias['approved_text'])
    return values


def audit(variant, kit, format_):
    issues = []
    lines = variant['lines']
    approved = {norm(v) for v in allowed_claims(kit)}
    if norm(lines.get('benefit_line', '')) not in approved:
        issues.append('Unapproved benefit claim; add an explicitly reviewed paraphrase or exact approved claim')
    # Hooks/problem/proof/CTA cannot smuggle an extra benefit through a different slot.
    allowed_copy = {'hook_line': kit['hooks'], 'problem_line': [kit['problem_line']],
                    'product_shot': [kit['product_line']], 'benefit_line': allowed_claims(kit),
                    'social_proof_line': [kit['social_proof_line']], 'cta_line': kit['ctas']}
    for slot, line in lines.items():
        if norm(line) not in {norm(t) for t in allowed_copy.get(slot, [])}:
            issues.append(f'{slot}: copy is outside the reviewed brand kit')
        issues.extend(f'{slot}: {i}' for i in scan(line, kit['banned_words']))
        if STRUCTURE.search(norm(line)) and norm(line) not in approved:
            issues.append(f'{slot}: unapproved structure/function claim')
    for claim in allowed_claims(kit):
        issues.extend('approved_claims: ' + i for i in scan(claim, kit['banned_words']))
    avatar = variant['avatar']
    if avatar.get('is_ai') is not True or kit.get('avatars_are_ai') is not True:
        issues.append('Kit and selected avatar must explicitly declare AI actors')
    spoken = ' '.join(lines.get(s['slot'], '') for s in format_['shots'])
    if RESULT.search(norm(spoken)):
        issues.append('AI actor cannot make first-person result or customer testimonial claims')
    for value in [variant.get('broll', ''), avatar.get('description', ''), *(s['visual'] for s in format_['shots']), kit.get('broll', '')]:
        issues.extend('visual: ' + i for i in scan(value, kit['banned_words']))
        if RESULT.search(norm(value)):
            issues.append('Testimonial assertion in visual direction')
    # Product facts are approved factual copy, not a bypass for medical claims.
    for value in kit['product_facts'].values():
        issues.extend('product_facts: ' + i for i in scan(str(value), kit['banned_words']))
    disclaimer = kit['required_disclaimer']
    canonical = norm(FDA_DISCLAIMER)
    singular = canonical.replace('these statements have', 'this statement has')
    has_claim = bool(lines.get('benefit_line')) or bool(STRUCTURE.search(spoken))
    if has_claim and norm(disclaimer) not in (canonical, singular):
        issues.append('Full FDA structure/function disclaimer required')
    count = len(words(spoken))
    wps = count / format_['duration_s']
    if not 2.0 <= wps <= 2.7:
        issues.append('Spoken pacing must be 2.0–2.7 words/sec')
    return {'variant_id': variant['id'], 'passed': not issues, 'issues': sorted(set(issues)),
            'word_count': count, 'duration_s': format_['duration_s'], 'words_per_second': round(wps, 3),
            'required_disclaimer': disclaimer, 'ai_disclosure': AI_DISCLOSURE,
            'human_approval_required': True, 'delivery_approved': False,
            'note': 'Text screening only. Claim substantiation, implied visuals and current destination policy require human review.'}
