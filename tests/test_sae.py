"""Stdlib unittest suite; external providers are mocked, media checks use real FFmpeg."""
import copy
import csv
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from sae.common import Error, load, save, ffmpeg, probe, sha
from sae.config import read_kit, read_format, FDA_DISCLAIMER
from sae.planner import dedupe, jaccard, variants, plan, read_plan
from sae.compliance import audit
from sae.costs import estimate, approve, tasks, ledger
from sae.render import render
from sae.exports import spec_check, export_video
from sae.qa import frame_is_black, word_match, qa_one
from sae.backends import Fal, request

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / 'examples/demo-brand/brand_kit.yaml'
FORMAT = ROOT / 'formats/talking-head-ugc.yaml'
PRICING = {'backends': {'fal': {'configured': True, 'image_usd': .01, 'clip_second_usd': .1, 'tts_character_usd': .001}}}


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        self.kit, self.format = read_kit(KIT), read_format(FORMAT)
        self.variant = variants(self.format, self.kit, 1)[0]
        self.value = {'version': 1, 'kit': self.kit, 'format': self.format, 'variants': [self.variant]}

    def test_all_five_formats_validate(self):
        paths = list((ROOT / 'formats').glob('*.yaml'))
        self.assertEqual(len(paths), 5)
        for path in paths:
            f = read_format(path)
            self.assertEqual(f['duration_s'], 20)
            self.assertTrue(path.with_suffix('.README.md').is_file())

    def test_timeline_rejects_gap_overlap_and_nan(self):
        for value in [1, -1, float('nan')]:
            f = copy.deepcopy(self.format); f['shots'][1]['start_s'] += value
            p = self.out / 'format.yaml'
            # NaN is invalid JSON/YAML in our contract, not silently accepted.
            p.write_text(json.dumps(f))
            with self.assertRaises(Error): read_format(p)

    def test_dedupe_jaccard(self):
        lines = ['a simple daily morning routine', 'a simple daily morning routine today', 'a different view of dinner']
        self.assertGreater(jaccard(lines[0], lines[1]), .8)
        self.assertEqual(dedupe(lines), [lines[0], lines[2]])
        self.assertEqual(jaccard('', ''), 1)

    def test_planner_ids_and_diversity_are_deterministic(self):
        first = variants(self.format, self.kit, 200)
        self.assertEqual(first, variants(self.format, self.kit, 200))
        self.assertEqual(len({v['id'] for v in first}), 200)
        self.assertGreater(len({v['avatar']['id'] for v in first[:10]}), 1)
        self.assertGreater(len({v['lines']['benefit_line'] for v in first[:10]}), 1)

    def test_planner_refuses_exhausted_matrix(self):
        self.kit.update(hooks=self.kit['hooks'][:1], ctas=self.kit['ctas'][:1], avatars=self.kit['avatars'][:1])
        with self.assertRaises(Error): variants(self.format, self.kit, 10)

    def test_compliant_sample(self):
        report = audit(self.variant, self.kit, self.format)
        self.assertTrue(report['passed'], report['issues'])
        self.assertTrue(2 <= report['words_per_second'] <= 2.7)
        self.assertFalse(report['delivery_approved'])

    def test_banned_disease_and_unicode_claims(self):
        for claim in ['Helps cure diabetes.', 'Prevents cancer.', 'Helps treat anxiety.', 'Ｃｕｒｅ illness.', 'cu\u200bre fatigue.']:
            v = copy.deepcopy(self.variant); v['lines']['benefit_line'] = claim
            self.assertFalse(audit(v, self.kit, self.format)['passed'])

    def test_unapproved_claim(self):
        self.variant['lines']['benefit_line'] = 'Helps support a stronger immune response.'
        self.assertFalse(audit(self.variant, self.kit, self.format)['passed'])

    def test_approved_claim_does_not_override_prohibition(self):
        claim = 'Helps cure diabetes.'
        self.kit['approved_claims'].append(claim)
        self.variant['lines']['benefit_line'] = claim
        self.assertFalse(audit(self.variant, self.kit, self.format)['passed'])

    def test_reviewed_paraphrase_only(self):
        alias = 'Helps support everyday wellbeing alongside healthy daily habits.'
        self.variant['lines']['benefit_line'] = alias
        self.assertFalse(audit(self.variant, self.kit, self.format)['passed'])
        self.kit['claim_paraphrases'] = [{'source': self.kit['approved_claims'][0], 'approved_text': alias}]
        self.assertTrue(audit(self.variant, self.kit, self.format)['passed'])

    def test_missing_or_partial_disclaimer(self):
        for value in ['', 'Not medical advice.', 'Not evaluated by FDA.']:
            self.kit['required_disclaimer'] = value
            self.assertFalse(audit(self.variant, self.kit, self.format)['passed'])

    def test_ai_first_person_testimonial_guard(self):
        for line in ['I lost weight after using this.', 'My results changed everything for me.', 'It cured my symptoms in days.']:
            self.variant['lines']['social_proof_line'] = line
            self.kit['social_proof_line'] = line
            self.assertFalse(audit(self.variant, self.kit, self.format)['passed'])

    def test_ai_declaration_is_required(self):
        self.kit['avatars_are_ai'] = False
        self.assertFalse(audit(self.variant, self.kit, self.format)['passed'])

    def test_visual_bypass_and_extra_claim_slot(self):
        self.variant['broll'] = 'Before and after body transformation'
        self.assertFalse(audit(self.variant, self.kit, self.format)['passed'])
        self.variant['broll'] = ''
        self.variant['lines']['hook_line'] = 'Supports an unapproved health outcome.'
        self.assertFalse(audit(self.variant, self.kit, self.format)['passed'])

    def test_pacing(self):
        self.format['duration_s'] = 50
        self.assertFalse(audit(self.variant, self.kit, self.format)['passed'])

    def test_estimator_units_and_unknown_rates(self):
        quote = estimate(self.value, PRICING, 'fal')
        self.assertEqual((quote['images'], quote['clips'], quote['seconds']), (6, 6, 36))
        self.assertGreater(quote['usd'], 3.6)
        self.assertIsNone(estimate(self.value, {}, 'fal')['usd'])
        self.assertEqual(estimate(self.value, {}, 'prompt-pack')['usd'], 0)

    def test_approval_refusal(self):
        quote = estimate(self.value, PRICING, 'fal')
        for amount in [None, 0, quote['usd'] - .01, float('nan'), float('inf'), -1]:
            with self.assertRaises(Error): approve(quote, amount)
        approve(quote, quote['usd'])
        with self.assertRaises(Error): approve(estimate(self.value, {}, 'fal'), 100)

    def test_gate_and_budget_before_backend(self):
        plan(FORMAT, KIT, 1, self.out / 'plan')
        with patch('sae.render.Fal') as backend:
            with self.assertRaises(Error): render(self.out / 'plan/variants.json', self.out / 'render', 'fal', PRICING, 0)
            backend.assert_not_called()
        value = load(self.out / 'plan/variants.json')
        value['variants'][0]['lines']['benefit_line'] = 'Cure diabetes now.'
        save(self.out / 'plan/variants.json', value)
        with patch('sae.render.Fal') as backend:
            with self.assertRaises(Error): render(self.out / 'plan/variants.json', self.out / 'reject', 'fal', PRICING, 100)
            backend.assert_not_called()

    def test_prompt_pack_full_and_resume_lock(self):
        plan(FORMAT, KIT, 10, self.out / 'plan')
        result = render(self.out / 'plan/variants.json', self.out / 'pack', 'prompt-pack', {})
        self.assertEqual(result['tasks_completed'], 130)
        self.assertEqual(len(list((self.out / 'pack').rglob('*.prompt.json'))), 130)
        self.assertFalse((self.out / 'pack/ledger.csv').exists())
        self.assertEqual(render(self.out / 'plan/variants.json', self.out / 'pack', 'prompt-pack', {}), result)
        with self.assertRaises(Error): render(self.out / 'plan/variants.json', self.out / 'pack', 'higgsfield', {})

    def test_asset_lock_detects_change(self):
        local = self.out / 'kit'; shutil.copytree(KIT.parent, local)
        plan(FORMAT, local / 'brand_kit.yaml', 1, self.out / 'plan')
        with (local / 'packshot.png').open('ab') as f: f.write(b'changed')
        with self.assertRaises(Error): read_plan(self.out / 'plan/variants.json')

    def test_ledger_actual_unknown_and_csv(self):
        task = tasks(self.value)[0]
        ledger(self.out / 'ledger.csv', task, .01, 'submitted_or_uncertain')
        with (self.out / 'ledger.csv').open() as handle:
            row = next(csv.DictReader(handle))
        self.assertEqual(row['actual_usd'], 'UNKNOWN')
        self.assertEqual(row['variant_id'], self.variant['id'])

    def test_keys_environment_only(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(Error): Fal()

    def test_saved_fal_job_does_not_resubmit(self):
        task = tasks(self.value)[0]
        save(self.out / (task['name'] + '.job.json'), {'request_id': 'saved-job'})
        def fake_request(method, url, payload=None, key=None):
            self.assertEqual(method, 'GET')
            return {'status': 'COMPLETED'} if url.endswith('/status') else {'images': [{'url': 'https://v3.fal.media/a.png'}]}
        with patch.dict(os.environ, {'FAL_KEY': 'test-only'}), patch('sae.backends.request', fake_request), patch('sae.backends.download', lambda url, p: p.write_bytes(b'image')):
            Fal().generate_image(task, self.out)
        self.assertTrue((self.out / task['name']).exists())

    def test_fal_image_contract_requests_actual_png(self):
        task = tasks(self.value)[0]
        task['aspect'] = '16:9'
        with patch.dict(os.environ, {'FAL_KEY': 'test-only'}), patch.object(Fal, '_generate') as call:
            Fal().generate_image(task, self.out)
        payload = call.call_args.args[2]
        self.assertEqual(payload['output_format'], 'png')
        self.assertEqual(payload['image_size'], 'landscape_16_9')
        self.assertTrue(payload['enable_safety_checker'])

    def test_ambiguous_request_refuses_retry(self):
        task = tasks(self.value)[0]
        (self.out / (task['name'] + '.pending')).touch()
        with patch.dict(os.environ, {'FAL_KEY': 'test-only'}), patch('sae.backends.request') as remote:
            with self.assertRaises(Error): Fal().generate_image(task, self.out)
            remote.assert_not_called()

    def test_word_match_is_independent(self):
        self.assertEqual(word_match('one two three', 'one two three'), 100)
        self.assertLess(word_match('one two three', 'different words'), 95)


class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.root = Path(cls.tmp.name)
        cls.video = cls.root / 'testsrc.mp4'
        ffmpeg(['-f', 'lavfi', '-i', 'testsrc2=size=1920x1080:rate=24', '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=44100',
                '-t', '2', '-c:v', 'libx264', '-profile:v', 'main', '-pix_fmt', 'yuv420p', '-preset', 'ultrafast',
                '-c:a', 'aac', '-ar', '44100', '-b:a', '128k', cls.video])

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_two_second_clip_rejected_for_amazon_sb(self):
        report = spec_check(probe(self.video), 'amazon_sb_16x9', self.video.stat().st_size)
        self.assertFalse(report['passed'])
        self.assertTrue(any('6–45' in reason for reason in report['reasons']))

    def test_listing_specs_and_wrong_aspect(self):
        meta = probe(self.video)
        self.assertTrue(spec_check(meta, 'amazon_listing', self.video.stat().st_size)['passed'])
        self.assertFalse(spec_check(meta, 'meta_9x16', self.video.stat().st_size)['passed'])

    def test_boundary_frames_measured(self):
        self.assertFalse(frame_is_black(self.video, 0))
        black = self.root / 'black.mp4'
        ffmpeg(['-f', 'lavfi', '-i', 'color=black:s=320x240:r=24', '-t', '2', '-c:v', 'libx264', black])
        self.assertTrue(frame_is_black(black, 0))

    def test_qa_unknown_does_not_pass(self):
        report = qa_one(self.video, 'amazon_listing', self.root / 'qa')
        self.assertFalse(report['passed'])
        self.assertEqual(report['caption_word_match_pct'], 'UNKNOWN')
        self.assertEqual(report['packshot_visible_s_from_provenance'], 'UNKNOWN')
        self.assertTrue((self.root / 'qa/testsrc.contact.png').exists())

    def test_no_audio_export_refuses(self):
        silent = self.root / 'silent.mp4'
        ffmpeg(['-i', self.video, '-an', '-c:v', 'copy', silent])
        with self.assertRaises(Error): export_video(silent, self.root / 'silent-out.mp4', 'amazon_listing')

class PreflightTests(unittest.TestCase):
    def test_contrast_and_output_boundary(self):
        from sae.preflight import contrast, safe_media_folder
        self.assertAlmostEqual(contrast('#000000', '#FFFFFF'), 21)
        self.assertEqual(contrast('#FFFFFF', '#FFFFFF'), 1)
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(Error): safe_media_folder(temp, '../../escape')

    def test_packshot_fingerprint_unchanged(self):
        from sae.preflight import preflight
        kit, format_ = read_kit(KIT), read_format(FORMAT)
        before = sha(KIT.parent / 'packshot.png')
        result = preflight({'kit': kit, 'format': format_})
        self.assertEqual(before, sha(KIT.parent / 'packshot.png'))
        self.assertEqual(len(result['font_sha256']), 64)


class InputBoundaryTests(unittest.TestCase):
    def test_secret_fields_rejected_without_echo(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'kit.yaml'
            path.write_text('{"nested": {"FAL_KEY": "never-display-fixture"}}')
            with self.assertRaises(Error) as exc:
                load(path)
            self.assertNotIn('never-display-fixture', str(exc.exception))

    def test_clip_references_start_image_not_packshot(self):
        kit, format_ = read_kit(KIT), read_format(FORMAT)
        value = {'kit': kit, 'format': format_, 'variants': variants(format_, kit, 1)}
        clip = next(t for t in tasks(value) if t['kind'] == 'clip')
        self.assertEqual(clip['references'], [{'file': 'image-00.png', 'role': 'unbranded_start_frame'}])
        self.assertNotIn('packshot.png', clip['prompt'])


if __name__ == '__main__':
    unittest.main()
