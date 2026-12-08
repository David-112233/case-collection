import json
import unittest
from .transport_diagnostics import safe_error


class SafeErrorTests(unittest.TestCase):
    def test_credential_echo_is_never_returned(self):
        error = RuntimeError('key=super-secret-token')
        error.raw_body = json.dumps({'error': {'message': 'super-secret-token', 'code': 'invalid_api_key'}})
        error.response_headers = {'Authorization': 'Bearer super-secret-token'}
        error.status_code = 401
        result = safe_error(error)
        self.assertNotIn('super-secret', json.dumps(result))
        self.assertEqual(result['api_error_code'], 'invalid_api_key')
        self.assertEqual(result['http_status'], 401)

    def test_untrusted_code_redacted(self):
        error = RuntimeError()
        error.raw_body = json.dumps({'code': 'secret-looking-data'})
        self.assertEqual(safe_error(error)['api_error_code'], 'UNRECOGNIZED_CODE_REDACTED')

    def test_dns_cause_numbers_kept_without_text(self):
        import socket
        error = RuntimeError('endpoint-secret')
        error.__cause__ = socket.gaierror(11001, 'endpoint-secret')
        result = safe_error(error)
        self.assertEqual(result['causes'][0]['errno'], 11001)
        self.assertNotIn('endpoint-secret', json.dumps(result))


if __name__ == '__main__':
    unittest.main()
