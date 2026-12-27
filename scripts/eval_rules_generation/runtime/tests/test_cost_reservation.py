"""Calibrated reservation bound, HTTP 400 refusals and the 1.3 output headroom (user 2026-12-27 "两处都改")."""
import base64
import json
import math
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from scripts.eval_rules_generation.runtime import cost_control as c
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.api_judge import TransportError


def png_url(width, height):
    header = b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + struct.pack('>II', width, height) + b'\x08\x02\x00\x00\x00'
    return 'data:image/png;base64,' + base64.b64encode(header + b'\x00' * 16).decode('ascii')


class Refusal(Exception):
    def __init__(self, status):
        super().__init__('synthetic refusal'); self.status_code = status


class ReservationTests(unittest.TestCase):
    QWEN = {'model': 'qwen3.8-max', 'max_output_tokens': 1000}

    def test_qwen_text_bound_uses_characters_not_utf8_bytes(self):
        prompt = '页面' * 300 + 'x' * 400          # 1000 characters, 2200 UTF-8 bytes
        expected = (math.ceil(1000 * 0.66) + 1024) * 12 + 1000 * 36
        self.assertAlmostEqual(c.reservation(prompt, [], self.QWEN), expected / 1e6)

    def test_qwen_image_bound_uses_28px_patches(self):
        url = png_url(1280, 800)
        expected = (1024 + 46 * 29 + 256) * 12 + 1000 * 36
        self.assertAlmostEqual(c.reservation('', [url], self.QWEN), expected / 1e6)
        # Unknown formats keep the full service-cap allowance.
        self.assertAlmostEqual(c.reservation('', ['data:image/jpeg;base64,AAAA'], self.QWEN),
                               ((1024 + 16384) * 12 + 1000 * 36) / 1e6)

    def test_uncalibrated_model_keeps_the_old_byte_bound(self):
        cfg = {'model': 'kimi-k3', 'max_output_tokens': 1000}
        prompt = '页面' * 10
        expected = (len(prompt.encode('utf8')) + 1024 + 92 * 58 + 2048) * 20 + 1000 * 100
        self.assertAlmostEqual(c.reservation(prompt, [png_url(1280, 800)], cfg), expected / 1e6)

    def test_calibration_margin_over_recorded_maxima(self):
        bounds = c.TOKEN_BOUNDS['qwen3.8-max']
        self.assertGreaterEqual(bounds['text_tokens_per_character'], 0.442 * 1.45)   # recorded max 0.442/char
        self.assertEqual(bounds['image_patch_px'], 28)  # one reserved token per patch vs recorded max 0.77


class RefusalTests(unittest.TestCase):
    def setUp(self):
        (c.ROOT / '.tmp').mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=c.ROOT / '.tmp'); self.addCleanup(self.tmp.cleanup)
        self.ledger = Path(self.tmp.name) / 'ledger.json'
        self.cfg = {'model': 'qwen3.8-max', 'accepted_response_models': ['qwen3.8-max'],
                    'enabled': True, 'budget_cny': 3, 'max_output_tokens': 500}

    def client(self, transport):
        client = c.CostClient(self.cfg, self.ledger, transport); self.addCleanup(client.close)
        return client

    def refusing(self, status):
        def transport(*_):
            raise TransportError(Refusal(status), {'message': 'synthetic'})
        return transport

    def test_http_400_is_recorded_unbilled_and_frees_the_hold(self):
        client = self.client(self.refusing(400))
        with self.assertRaises(TransportError):
            client('test', [])
        row = client.state['attempts'][0]
        self.assertEqual((row['status'], row['http_status']), ('REJECTED_UNBILLED', 400))
        self.assertEqual(client.state['unknown_reserved_cny'], 0)
        self.assertTrue(client.halted)
        disk = json.loads(self.ledger.read_text('utf8'))
        self.assertEqual(disk['attempts'][0]['status'], 'REJECTED_UNBILLED')
        self.assertEqual(c.held_reserved_cny(disk['attempts']), 0)
        client.close()
        # A later process may continue the same ledger: the refusal does not hold or halt it.
        ok = Mock(return_value={'content': '{}', 'model': 'qwen3.8-max', 'request_id': 'r',
                                'usage': {'prompt_tokens': 10, 'completion_tokens': 2}})
        resumed = self.client(ok)
        self.assertFalse(resumed.halted)
        resumed('test', []); ok.assert_called_once()

    def test_other_transport_failures_stay_billing_unknown(self):
        for status in (None, 429, 500):
            with self.subTest(status=status):
                self.ledger.unlink(missing_ok=True)
                client = self.client(self.refusing(status))
                with self.assertRaises(TransportError):
                    client('test', [])
                row = client.state['attempts'][0]
                self.assertEqual(row['status'], 'BILLING_UNKNOWN')
                self.assertEqual(client.state['unknown_reserved_cny'], row['reserved_cny'])
                client.close()


class HeadroomTests(unittest.TestCase):
    def test_sixteen_tasks_fit_one_request_at_1_3(self):
        tasks = [{'request': {'members': [{'member_id': 'm00001'}]}} for _ in range(16)]
        inline = {'light_inline_severity': 'continuous-band/1.0', 'max_output_tokens': 6000}
        self.assertGreater(light.output_estimate(tasks, {**inline, 'light_output_token_multiplier': 2}), 6000)
        self.assertLessEqual(light.output_estimate(tasks, {**inline, 'light_output_token_multiplier': 1.3}), 6000)


if __name__ == '__main__':
    unittest.main()
