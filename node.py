import argparse
import json
import threading
from net import serve
from quorum import Replica

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,required=True);p.add_argument('--id',type=int,required=True)
    p.add_argument('--peers',required=True);p.add_argument('--interval',type=float,default=2);p.add_argument('--paused',action='store_true');a=p.parse_args()
    node=Replica(a.id,json.loads(a.peers),a.interval)
    node.gossip_enabled = not a.paused
    serve(a.port,node.dispatch,lambda:threading.Thread(target=node.gossip,daemon=True).start())
