import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import call, patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_registry as registry


class RegistryDocumentationChecks(unittest.TestCase):
    documentation = "https://github.com/TitanCSA/Browser-Control-SDK/blob/main/SDK/Python/README.md"
    source = "https://raw.githubusercontent.com/TitanCSA/Browser-Control-SDK/main/SDK/Python/README.md"

    def failure(self, address, status):
        return HTTPError(address, status, "Unavailable", {}, None)

    def test_npm_homepage_matches_the_maintained_sdk_guide(self):
        row = {
            "name": "interceptor-sdk", "version": "1.0.1", "ecosystem": "npm",
            "metadata_url": "https://registry.npmjs.org/interceptor-sdk/1.0.1",
            "documentation_url": "https://github.com/TitanCSA/sdk-packages/tree/main/projects/Interceptor/Interceptor-JavaScript-npm#readme",
        }
        doc = {
            "name": row["name"], "version": row["version"], "homepage": row["documentation_url"],
            "dist": {"integrity": "sha512-fixture"},
        }
        with patch.object(registry, "read", return_value=json.dumps(doc).encode()):
            self.assertEqual(registry.verify(row), "interceptor-sdk 1.0.1 (npm)")
        doc["homepage"] = "https://github.com/TitanCSA/Interceptor/tree/main/Interceptor-JavaScript-npm#readme"
        with patch.object(registry, "read", return_value=json.dumps(doc).encode()):
            with self.assertRaisesRegex(ValueError, "different SDK guide"):
                registry.verify(row)

    def test_pubdev_verifies_the_download_against_registry_metadata(self):
        archive = b"reviewed Dart package"
        row = {
            "ecosystem": "pubdev",
            "name": "interceptor_keyboard_mouse_read",
            "version": "1.0.11",
            "metadata_url": "https://pub.dev/api/packages/interceptor_keyboard_mouse_read/versions/1.0.11",
            "verified_archive": {
                "url": "https://pub.dev/api/archives/interceptor_keyboard_mouse_read-1.0.11.tar.gz",
                "sha256": sha256(archive).hexdigest(),
            },
        }
        metadata = json.dumps({
            "version": row["version"],
            "pubspec": {"name": row["name"]},
            "archive_url": row["verified_archive"]["url"],
            "archive_sha256": row["verified_archive"]["sha256"],
        }).encode()
        with patch.object(registry, "read", side_effect=[metadata, archive]):
            self.assertEqual(registry.verify(row), "interceptor_keyboard_mouse_read 1.0.11 (pubdev)")
        with patch.object(registry, "read", side_effect=[metadata, b"different contents"]):
            with self.assertRaisesRegex(ValueError, "differs from the reviewed package"):
                registry.verify(row)

    def test_rubygems_documentation_matches_when_declared(self):
        row = {
            "name": "vdevice", "version": "1.0.1", "ecosystem": "rubygems",
            "metadata_url": "https://rubygems.org/api/v2/rubygems/vdevice/versions/1.0.1.json",
            "documentation_url": "https://github.com/TitanCSA/sdk-packages/tree/main/projects/Vdevice/Vdevice-Ruby-rubygems#readme",
            "registry_documentation_verified": True,
            "verified_archive": {"url": "https://rubygems.org/gems/vdevice-1.0.1.gem", "sha256": "a" * 64},
        }
        doc = {
            "name": row["name"], "version": row["version"], "documentation_uri": row["documentation_url"],
            "gem_uri": row["verified_archive"]["url"], "sha": row["verified_archive"]["sha256"],
        }
        with patch.object(registry, "read", return_value=json.dumps(doc).encode()):
            self.assertEqual(registry.verify(row), "vdevice 1.0.1 (rubygems)")
        doc["documentation_uri"] = "https://github.com/TitanCSA/Vdevice/tree/main/Vdevice-Ruby-rubygems/docs"
        with patch.object(registry, "read", return_value=json.dumps(doc).encode()):
            with self.assertRaisesRegex(ValueError, "different SDK guide"):
                registry.verify(row)

    def test_maven_mirror_preserves_the_archive_pin(self):
        package = "io/github/titancsa/example/1.0.0/example-1.0.0"
        pom = (b'<project xmlns="http://maven.apache.org/POM/4.0.0">'
               b'<groupId>io.github.titancsa</groupId><artifactId>example</artifactId><version>1.0.0</version></project>')
        jar = b"example jar fixture"
        row = {
            "name": "io.github.titancsa:example", "version": "1.0.0", "ecosystem": "maven",
            "metadata_url": registry.MAVEN_CENTRAL + package + ".pom",
            "verified_archive": {"url": registry.MAVEN_CENTRAL + package + ".jar", "sha256": sha256(jar).hexdigest()},
        }
        with patch.object(registry, "read", side_effect=[pom, jar]) as read:
            registry.verify(row, maven_mirror=True)
        self.assertEqual(read.call_args_list, [call(registry.GOOGLE_MAVEN_MIRROR + package + ext) for ext in (".pom", ".jar")])
        with patch.object(registry, "read", side_effect=[pom, b"different fixture"]):
            with self.assertRaisesRegex(ValueError, "differs from the reviewed package"):
                registry.verify(row, maven_mirror=True)

    def test_direct_maven_rate_limit_is_not_retried(self):
        address = registry.MAVEN_CENTRAL + "example.pom"
        with patch.object(registry, "urlopen", side_effect=self.failure(address, 429)) as fetch:
            with self.assertRaises(HTTPError):
                registry.read(address)
        self.assertEqual(fetch.call_count, 1)

    def test_recovers_from_transient_github_view_error(self):
        with patch.object(registry, "read", side_effect=[self.failure(self.documentation, 503), b"# Python SDK"]) as read:
            registry.verify_documentation(self.documentation)
        self.assertEqual(read.call_args_list, [call(self.documentation), call(self.source)])

    def test_a_broken_github_view_still_fails(self):
        with patch.object(registry, "read", side_effect=self.failure(self.documentation, 404)) as read:
            with self.assertRaisesRegex(ValueError, "404"):
                registry.verify_documentation(self.documentation)
        read.assert_called_once_with(self.documentation)

    def test_a_missing_file_cannot_mask_the_view_error(self):
        with patch.object(registry, "read", side_effect=[self.failure(self.documentation, 503), self.failure(self.source, 404)]):
            with self.assertRaisesRegex(ValueError, "503.*404"):
                registry.verify_documentation(self.documentation)

    def test_a_third_party_site_has_no_raw_retry(self):
        address = self.documentation.replace("TitanCSA", "another-author")
        with patch.object(registry, "read", side_effect=self.failure(address, 503)) as read:
            with self.assertRaisesRegex(ValueError, "503"):
                registry.verify_documentation(address)
        read.assert_called_once_with(address)
