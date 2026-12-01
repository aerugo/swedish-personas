"""Bound the public scanner's secret handling and local-only transport."""
import io
import json
from pathlib import Path
import sys
import unittest
import zipfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_public_delivery import Inspection, NoRedirect, loopback_opener, validate_public_trace, serialized_result


class PublicAuditTests(unittest.TestCase):
    def test_exact_credential_is_detected_without_recording_its_value(self):
        credential = b"explicitly-fake-credential-for-unit-test"
        inspection = Inspection(credential)
        inspection.bytes(b"before " + credential + b" after " + credential, "/test")
        self.assertEqual(inspection.findings[0]["count"], 2)
        self.assertNotIn(credential.decode(), json.dumps(inspection.findings))

    def test_embedded_provider_reasoning_is_detected_but_request_effort_is_allowed(self):
        inspection = Inspection(b"unused-test-credential")
        value = {"request": {"reasoning_effort": "low"}, "saved_json": json.dumps(
            {"response": {"choices": [{"message": {"reasoning_content": "Fixture private reasoning"}}]}})}
        inspection.content(json.dumps(value).encode(), "/test.json", ".json")
        self.assertEqual(len(inspection.reasoning), 1)
        self.assertTrue(inspection.reasoning[0]["provider_context_candidate"])
        self.assertIn("<embedded-json>", inspection.reasoning[0]["json_pointer"])
        self.assertNotIn("Fixture private reasoning", json.dumps(inspection.reasoning))

    def test_authored_analysis_is_an_unclassified_candidate_not_silently_deleted(self):
        inspection = Inspection(b"unused-test-credential")
        inspection.value({"categories": {"C01": {"analysis": "An authored explanation."}}}, "/report.json")
        self.assertFalse(inspection.reasoning[0]["provider_context_candidate"])
        self.assertNotIn("classification", inspection.reasoning[0])

    def test_unicode_escaped_credential_and_embedded_json_in_array_are_inspected(self):
        credential = b"hidden-credential-unit-test"
        inspection = Inspection(credential)
        escaped = "".join("\\u%04x" % char for char in credential)
        inspection.content(('{"value":"' + escaped + '"}').encode(), "/escaped.json", ".json")
        self.assertEqual(inspection.findings[0]["scope"], "decoded_string_value")
        inspection.value([json.dumps({"reasoning_content": ["private fixture"]})], "/array.json")
        self.assertTrue(inspection.reasoning[0]["provider_context_candidate"])
        self.assertEqual(inspection.reasoning[0]["value_type"], "list")

    def test_trace_rejects_raw_transport_fields_even_without_reasoning(self):
        trace = {"id": "fixture", "stages": [{"receipt": {
            "request": {"messages": [{"role": "user", "content": "fixture"}]}}}]}
        validate_public_trace(trace)
        for field in ("response", "raw_response", "headers"):
            trace["stages"][0]["receipt"][field] = {"otherwise": "harmless fixture"}
            with self.assertRaisesRegex(ValueError, "non-allowlisted"):
                validate_public_trace(trace)
            del trace["stages"][0]["receipt"][field]

    def test_decoded_secret_keys_cannot_escape_through_report_output(self):
        credential = b"unit-test-secret-key"
        inspection = Inspection(credential)
        inspection.value({credential.decode(): {"analysis": "fixture"}}, "/test.json")
        self.assertTrue(any(f["scope"] == "decoded_object_key" for f in inspection.findings))
        with self.assertRaisesRegex(ValueError, "Refusing to output"):
            serialized_result({"reasoning": inspection.reasoning}, credential)
        self.assertNotIn(credential, serialized_result({"findings": inspection.findings}, credential))

    def test_malformed_json_and_embedded_html_are_visible(self):
        inspection = Inspection(b"unused-test-credential")
        inspection.content(b"{broken", "/bad.json", ".json")
        inspection.content(b'<script type="application/json">{broken</script>', "/bad.html", ".html")
        self.assertEqual([x["route"] for x in inspection.parse_errors], ["/bad.json", "/bad.html"])

    def test_compressed_workbook_and_pdf_bytes_are_scanned(self):
        credential = b"fake-credential-hidden-in-container"
        inspection = Inspection(credential)
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as book:
            book.writestr("xl/sharedStrings.xml", b"<text>" + credential + b"</text>")
        workbook = inspection.binary(archive.getvalue(), "/book.xlsx", ".xlsx")
        pdf = inspection.binary(b"stream\n" + zlib.compress(credential) + b"\nendstream", "/file.pdf", ".pdf")
        self.assertEqual(workbook["units_decoded"], 1)
        self.assertEqual(pdf["units_decoded"], 1)
        self.assertEqual({f["route"] for f in inspection.findings}, {"/book.xlsx", "/file.pdf"})
        self.assertNotIn(credential.decode(), json.dumps(inspection.findings))

    def test_transport_accepts_only_loopback_origin_without_redirects(self):
        for origin in ("http://127.0.0.1:8765", "http://[::1]:8765/"):
            self.assertIsNotNone(loopback_opener(origin))
        for origin in ("https://example.com", "http://example.com", "http://localhost", "http://localhost.example.com", "http://user:password@127.0.0.1", "http://127.0.0.1/path", "http://127.0.0.1?x=1", "http://127.0.0.1#fragment"):
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                loopback_opener(origin)
        with self.assertRaisesRegex(ValueError, "must not redirect"):
            NoRedirect().redirect_request(None, None, None, None, None, None)


if __name__ == "__main__":
    unittest.main()
