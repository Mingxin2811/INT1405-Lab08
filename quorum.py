import json
import random
import threading
import time
import uuid
from net import rpc,RPCError

def version(record):return tuple(record['version']) if record else (0,'')

class Replica:
    def __init__(self,index,peers,interval=2):
        self.index=index;self.peers=peers;self.interval=interval
        self.records={};self.locks={};self.lock=threading.RLock();self.gossip_enabled=True
    def locked(self,key):
        state=self.locks.get(key,{})
        return state.get('writer') is not None or bool(state.get('readers'))
    def merge_records(self,records):
        for key,record in records.items():
            if not self.locked(key) and version(record)>version(self.records.get(key)):
                self.records[key]=record
                print(f'[S{self.index+1}] GOSSIP apply {key} v={record["version"]} tombstone={record["is_tombstone"]}',flush=True)
    def dispatch(self,msg):
        with self.lock:
            op=msg['op']
            if op=='snapshot':return json.loads(json.dumps(self.records))
            if op=='gossip_enabled':self.gossip_enabled=bool(msg['enabled']);return True
            if op=='sync':
                self.merge_records(msg['records']);return json.loads(json.dumps(self.records))
            key=msg['key'];tx=msg['tx']
            state=self.locks.setdefault(key,{'writer':None,'readers':set()})
            if op=='lock':
                if msg['mode']=='read':
                    if state['writer'] not in [None,tx]:return {'granted':False}
                    state['readers'].add(tx)
                elif msg['mode']=='write':
                    if state['writer'] not in [None,tx] or (state['readers']-{tx}):return {'granted':False}
                    state['writer']=tx
                else:raise ValueError('invalid lock mode')
                return {'granted':True,'record':self.records.get(key)}
            if op=='unlock':
                if state['writer']==tx:state['writer']=None
                state['readers'].discard(tx);return True
            if op=='put':
                if state['writer']!=tx:raise ValueError('exclusive quorum lock required')
                record=msg['record']
                if version(record)<=version(self.records.get(key)):raise ValueError('version must increase')
                self.records[key]=record
                print(f'[S{self.index+1}] WRITE ACK {key} v={record["version"]} deleted={record["is_tombstone"]}',flush=True)
                return True
            raise ValueError('unknown operation')
    def gossip(self):
        rng=random.Random(self.index)
        while True:
            time.sleep(self.interval)
            with self.lock:enabled=self.gossip_enabled;records=json.loads(json.dumps(self.records))
            if not enabled:continue
            # Exchange both versions of the write set in one request and response.
            target_id = rng.choice([i for i in range(len(self.peers)) if i != self.index])
            target = self.peers[target_id]
            print(f'[S{self.index+1}] PUSH-PULL S{target_id+1} (chu kỳ {self.interval:g}s)', flush=True)
            try:
                result=rpc(target,{'op':'sync','records':records},.4)
                with self.lock:self.merge_records(result)
            except (OSError,RPCError):pass

class QuorumClient:
    def __init__(self,peers,nr=3,nw=3):
        n=len(peers)
        if len({tuple(peer) for peer in peers}) != n:
            raise ValueError('replica endpoints must be distinct')
        if type(nr) is not int or type(nw) is not int:
            raise ValueError('quorums must be integer vote counts')
        if not (1<=nr<=n and 1<=nw<=n and nr+nw>n and 2*nw>n):
            raise ValueError('require NR+NW>N and 2NW>N')
        self.peers=peers;self.nr=nr;self.nw=nw;self.writer=uuid.uuid4().hex
    def acquire(self,key,mode,count,tx):
        holders=[]
        try:
            for addr in self.peers:
                try:
                    result=rpc(addr,{'op':'lock','mode':mode,'tx':tx,'key':key},.3)
                    if result['granted']:holders.append((addr,result['record']))
                except (OSError,RPCError):continue
                if len(holders)==count:return holders
            raise RuntimeError(f'{mode} quorum unavailable: {len(holders)}/{count}')
        except BaseException:
            self.release(key,tx,holders);raise
    def release(self,key,tx,holders):
        for addr,_ in holders:
            try:rpc(addr,{'op':'unlock','tx':tx,'key':key},.3)
            except (OSError,RPCError):pass
    def read(self,key):
        tx=uuid.uuid4().hex;holders=self.acquire(key,'read',self.nr,tx)
        try:
            # A quorum can include replicas that have yet to receive the latest version.
            record=max((r for _,r in holders if r),key=version,default=None)
            versions = [version(r)[0] for _, r in holders]
            print(f'[PROXY] READ {key} votes={versions}, latest={version(record)[0]}', flush=True)
            return None if record is None or record['is_tombstone'] else record['value']
        finally:self.release(key,tx,holders)
    def write(self,key,value,delete=False):
        tx=uuid.uuid4().hex;holders=self.acquire(key,'write',self.nw,tx)
        try:
            counter=max((version(r)[0] for _,r in holders),default=0)+1
            record={'value':None if delete else value,'version':[counter,self.writer],'is_tombstone':delete}
            acks=0
            for addr,_ in holders:
                try:acks+=bool(rpc(addr,{'op':'put','tx':tx,'key':key,'record':record},.5))
                except (OSError,RPCError):pass
            if acks<self.nw:raise RuntimeError('write outcome uncertain after partial acknowledgements')
            return record
        finally:self.release(key,tx,holders)
    def delete(self,key):return self.write(key,None,True)
