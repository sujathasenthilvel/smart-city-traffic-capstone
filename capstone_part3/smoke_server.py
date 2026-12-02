"""Verify the real localhost HTTP server and stop it after the smoke test."""
import json
import logging
import subprocess
import sys
import time
from pathlib import Path
import httpx
from common import HERE,ROOT

logger=logging.getLogger(__name__)


def run():
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    with (HERE/'server_smoke.log').open('w',encoding='utf-8') as log:
        server=subprocess.Popen([sys.executable,str(HERE/'serve.py')],cwd=str(ROOT),stdout=log,stderr=log,creationflags=flags)
        try:
            with httpx.Client(base_url='http://127.0.0.1:8000',timeout=10) as client:
                for _ in range(40):
                    if server.poll() is not None:raise RuntimeError('Server exited; check server_smoke.log')
                    try:
                        response=client.get('/health')
                        if response.status_code==200:break
                    except httpx.TransportError:pass
                    time.sleep(.25)
                else:raise RuntimeError('Server did not become ready')
                expected=json.loads((HERE/'outputs/api_evidence.json').read_text(encoding="utf-8"))
                prediction=client.post('/predict',json=expected['valid_request'])
                assert prediction.status_code==200
                result={'health_status':response.status_code,'prediction_status':prediction.status_code,
                        'response':prediction.json(),'transport':'actual localhost HTTP, server stopped after test'}
                (HERE/'outputs/live_api_evidence.json').write_text(json.dumps(result,indent=2))
                logger.info('Real localhost API smoke test PASS')
        finally:
            server.terminate()
            try:server.wait(timeout=10)
            except subprocess.TimeoutExpired:server.kill();server.wait(timeout=5)


if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'capstone_part2'));from pipeline import configure_logging
    configure_logging(HERE/'server_verification.log');run()
