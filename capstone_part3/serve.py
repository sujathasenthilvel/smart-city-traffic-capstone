"""Start the local deployment simulation with application file and console logging."""
import logging
import sys
import uvicorn
from common import ROOT,HERE
sys.path.insert(0,str(ROOT/'capstone_part2'))
from pipeline import configure_logging
logger=logging.getLogger(__name__)

if __name__=='__main__':
    configure_logging(HERE/'api.log')
    logger.info('Serving local deployment simulation at 127.0.0.1:8000')
    uvicorn.run('api:app',host='127.0.0.1',port=8000,log_config=None)
