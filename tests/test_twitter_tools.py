import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from scripts import twitter_tools


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps({"media_id_string": "media-1"}).encode()


class TwitterToolsTests(unittest.TestCase):
    def test_current_user_id_uses_oauth_user_context(self):
        with patch.object(
            twitter_tools,
            "_get",
            return_value={"data": {"id": "user-1"}},
        ) as get:
            user_id = twitter_tools._current_user_id()

        self.assertEqual(user_id, "user-1")
        get.assert_called_once_with("/users/me", auth="oauth")

    def test_mentions_use_oauth_user_context(self):
        args = SimpleNamespace(max_results=10)
        with (
            patch.object(twitter_tools, "_current_user_id", return_value="user-1"),
            patch.object(twitter_tools, "_get", return_value={"data": []}) as get,
            patch("builtins.print"),
        ):
            result = twitter_tools.cmd_mentions(args)

        self.assertEqual(result, {"data": []})
        get.assert_called_once_with(
            "/users/user-1/mentions",
            {
                "max_results": 10,
                "tweet.fields": "created_at,author_id,public_metrics",
            },
            auth="oauth",
        )

    def test_media_upload_requires_write_credentials(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(
                EnvironmentError,
                "TWITTER_API_KEY not set",
            ):
                twitter_tools._upload_media("unused.jpg")

    def test_media_upload_quotes_oauth_header_values(self):
        credentials = {
            "TWITTER_API_KEY": "key",
            "TWITTER_API_SECRET": "secret",
            "TWITTER_ACCESS_TOKEN": "token",
            "TWITTER_ACCESS_SECRET": "access-secret",
        }

        with tempfile.NamedTemporaryFile(suffix=".jpg") as image:
            image.write(b"synthetic-image")
            image.flush()
            with (
                patch.dict(os.environ, credentials, clear=True),
                patch.object(twitter_tools.secrets, "token_hex", return_value="nonce"),
                patch.object(twitter_tools.time, "time", return_value=123),
                patch.object(
                    twitter_tools.urllib.request,
                    "urlopen",
                    return_value=FakeResponse(),
                ) as urlopen,
            ):
                media_id = twitter_tools._upload_media(image.name)

        request = urlopen.call_args.args[0]
        authorization = request.get_header("Authorization")

        self.assertEqual(media_id, "media-1")
        self.assertIn('oauth_consumer_key="key"', authorization)
        self.assertIn('oauth_nonce="nonce"', authorization)
        self.assertIn('oauth_signature="', authorization)
        self.assertNotIn("oauth_consumer_key=key", authorization)


if __name__ == "__main__":
    unittest.main()
