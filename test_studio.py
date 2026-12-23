import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

import studio


def catalog(graph):
    info = {n["class_type"]: {} for n in graph.values()}
    for kind, (field, name) in studio.MODELS.items():
        info[kind] = {"input": {"required": {field: [[name]]}}}
    return info


class StudioTests(unittest.TestCase):
    def test_profiles(self):
        for name, (w, h, count) in studio.PROFILES.items():
            for vertical in (False, True):
                graph = studio.workflow("céu", name, vertical, seed=1)
                inputs = {n["class_type"]: n["inputs"] for n in graph.values()}
                latent = inputs["Wan22ImageToVideoLatent"]
                self.assertEqual((latent["width"], latent["height"]), (h, w) if vertical else (w, h))
                self.assertEqual(latent["length"], count)
                self.assertEqual((w % 32, h % 32, count % 4), (0, 0, 1))
                self.assertNotIn("start_image", latent)
                self.assertEqual(inputs["KSampler"]["seed"], 1)
                for node in graph.values():
                    for value in node["inputs"].values():
                        if isinstance(value, list):
                            self.assertIn(value[0], graph)

    def test_photo(self):
        graph = studio.workflow("mar", image="praia.jpg")
        latent = next(n for n in graph.values() if n["class_type"] == "Wan22ImageToVideoLatent")
        key = latent["inputs"]["start_image"][0]
        self.assertEqual(graph[key]["inputs"]["image"], "praia.jpg")

    def test_validation(self):
        for image in ("../foto.jpg", "a.exe", r"C:\a.png"):
            with self.assertRaises(ValueError):
                studio.workflow("teste", image=image)
        with self.assertRaises(ValueError):
            studio.workflow(" ")
        with self.assertRaises(ValueError):
            studio.request(65536, "/object_info")

    def test_missing_model_blocks_post(self):
        graph = studio.workflow("cena")
        info = catalog(graph)
        info["VAELoader"]["input"]["required"]["vae_name"] = [[]]
        with patch("studio.request", return_value=info) as request:
            with self.assertRaisesRegex(ValueError, "wan2.2_vae"):
                studio.submit(8000, graph)
            request.assert_called_once_with(8000, "/object_info")

    def test_history(self):
        with patch("studio.request", return_value={}):
            self.assertIn("fila", studio.status(8000, "abc"))
        with patch("studio.request", return_value={"abc": {"status": {"status_str": "error"}}}):
            self.assertIn("Falha", studio.status(8000, "abc"))

    def test_local_api(self):
        graph = studio.workflow("café")
        received = []

        class Handler(BaseHTTPRequestHandler):
            def reply(self, value):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(value).encode())

            def do_GET(self):
                self.reply({"/object_info": catalog(graph), "/history/abc": {
                    "abc": {"status": {"status_str": "success"},
                            "outputs": {"9": {"images": [{"filename": "teste.mp4"}]}}}
                }}[self.path])

            def do_POST(self):
                received.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.reply({"prompt_id": "abc"})

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                job = studio.submit(server.server_port, graph)
                self.assertEqual(received, [("/prompt", {"prompt": graph})])
                self.assertIn("teste.mp4", studio.status(server.server_port, job))
            finally:
                server.shutdown()
                thread.join()
