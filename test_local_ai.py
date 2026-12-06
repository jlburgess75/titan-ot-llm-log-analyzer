import io
import json
import unittest
from unittest.mock import patch, MagicMock
from local_ai import explain_locally, NoRedirect

REPORT={"engine_version":"0.6.0","input_sha256":"abc","coverage":"unknown","finding_counts":{},"findings":[]}

class LocalAITests(unittest.TestCase):
    def test_local_only(self):
        opener=MagicMock()
        response=MagicMock()
        response.__enter__.return_value=response
        response.read.return_value=b'{"response":"No telemetry","done":true}'
        opener.open.return_value=response
        with patch("local_ai.build_opener",return_value=opener):
            result=explain_locally(REPORT,"test")
        self.assertEqual(result["status"],"unverified_model_commentary")
        self.assertEqual(opener.open.call_args.args[0].full_url,"http://127.0.0.1:11434/api/generate")
    def test_bad_model(self):
        with self.assertRaises(ValueError): explain_locally(REPORT,"bad model")
    def test_redirect(self):
        with self.assertRaises(ValueError): NoRedirect().redirect_request(None,None,302,"",{},"http://example.com")
    def test_invalid_report(self):
        with self.assertRaises(ValueError): explain_locally({},"test")

if __name__=="__main__": unittest.main()
