"""Run an installed CLI against a synthetic loopback Responses API."""
import json
import os
import shutil
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from codex_demo import SCHEMA, SOURCE, smoke


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.schema_ok = body['text']['format']['schema'] == SCHEMA
        receipt = dict(artifact=SOURCE, source_quote=SOURCE, artifact_quote=SOURCE,
                       operation='copy', limitation='returns only')
        item = dict(type='message', id='msg_1', role='assistant', status='completed',
                    content=[dict(type='output_text', text=json.dumps(receipt))])
        usage = dict(input_tokens=100, output_tokens=20, total_tokens=120,
                     input_tokens_details=dict(cached_tokens=10))
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.end_headers()
        for event in [dict(type='response.created', response=dict(id='resp_1')),
                      dict(type='response.output_item.added', item=dict(item, content=[])),
                      dict(type='response.output_item.done', item=item),
                      dict(type='response.completed', response=dict(id='resp_1', usage=usage))]:
            self.wfile.write(('data: ' + json.dumps(event) + '\n\n').encode())


def check():
    with tempfile.TemporaryDirectory() as home, HTTPServer(('127.0.0.1', 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/v1'
        opts = ['-m', 'gpt-5', '-c', 'model_provider="fixture"', '-c',
                'model_providers.fixture={name="Fixture",wire_api="responses",base_url="' + url + '"}']
        try:
            trace = smoke(shutil.which('codex') or 'codex', options=opts,
                          env=dict(PATH=os.environ['PATH'], HOME=home, CODEX_HOME=home))
        finally:
            server.shutdown()
        print(json.dumps(trace, indent=2))
        return (getattr(server, 'schema_ok', False) and len(trace) == 1 and
                trace[0]['decision'] == 'READY_FOR_SEMANTIC_REVIEW' and
                trace[0]['usage'] == dict(input_tokens=100, cached_input_tokens=10, output_tokens=20))


if __name__ == '__main__':
    raise SystemExit(0 if check() else 1)
