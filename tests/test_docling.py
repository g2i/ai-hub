import gzip
import unittest
from unittest.mock import patch

import httpx
from fastapi import Request

from app.services.docling import DoclingService


class DoclingResponseTests(unittest.IsolatedAsyncioTestCase):
    async def proxy(self, upstream):
        with patch("app.services.docling.httpx.AsyncClient") as client:
            client.return_value.__aenter__.return_value.get.return_value = upstream
            return await DoclingService.proxy_request(
                Request({"type": "http"}), "/result", method="GET"
            )

    async def test_gzip_headers_match_decoded_body(self):
        data = b'{"status":"complete"}'
        response = await self.proxy(httpx.Response(
            200, content=gzip.compress(data),
            headers={"Content-Encoding": "gzip", "Content-Type": "application/json"},
        ))
        self.assertEqual(response.body, data)
        self.assertNotIn("content-encoding", response.headers)
        self.assertEqual(response.headers["content-length"], str(len(data)))
        self.assertEqual(response.headers["content-type"], "application/json")

    async def test_chunked_response_is_already_buffered(self):
        response = await self.proxy(httpx.Response(
            202, content=b"pending", headers={"Transfer-Encoding": "chunked"},
        ))
        self.assertEqual(response.status_code, 202)
        self.assertNotIn("transfer-encoding", response.headers)
        self.assertEqual(response.headers["content-length"], "7")
