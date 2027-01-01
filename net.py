"""Small framed JSON/TCP transport and subprocess demo harness for this lab."""
import json
import socket
import socketserver
import struct
import subprocess
import sys
import time
from pathlib import Path

MAX_FRAME = 8 * 1024 * 1024

class RPCError(RuntimeError): pass

def exact(sock,n):
    chunks=bytearray()
    while len(chunks)<n:
        part=sock.recv(n-len(chunks))
        if not part:raise ConnectionError('incomplete TCP frame')
        chunks.extend(part)
    return bytes(chunks)

def receive(sock):
    size=struct.unpack('!I',exact(sock,4))[0]
    if not 0<size<=MAX_FRAME:raise ValueError('invalid frame length')
    return json.loads(exact(sock,size))

def send(sock,data):
    raw=json.dumps(data,separators=(',',':'),ensure_ascii=False).encode('utf-8')
    if len(raw)>MAX_FRAME:raise ValueError('frame too large')
    sock.sendall(struct.pack('!I',len(raw))+raw)

def rpc(address,message,timeout=1):
    with socket.create_connection(tuple(address),timeout=timeout) as sock:
        sock.settimeout(timeout);send(sock,message);result=receive(sock)
    if not result['ok']:raise RPCError(result['error'])
    return result['result']

def serve(port,dispatch,on_ready=None):
    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            self.request.settimeout(10)
            try:
                msg=receive(self.request)
                result={'ready':True} if msg.get('op')=='ping' else dispatch(msg)
                response={'ok':True,'result':result}
            except (ValueError,KeyError,TypeError,RuntimeError,OSError) as exc:
                response={'ok':False,'error':str(exc)}
            try:send(self.request,response)
            except OSError:pass
    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address=True;daemon_threads=True
    with Server(('127.0.0.1',int(port)),Handler) as server:
        if on_ready:on_ready()
        print(f'[SERVER] READY 127.0.0.1:{port}',flush=True)
        server.serve_forever(poll_interval=.05)

def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));return sock.getsockname()[1]

def wait_until(condition,timeout=8):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        try:
            result=condition()
            if result:return result
        except (OSError,RPCError):pass
        time.sleep(.04)
    raise AssertionError('condition did not converge before timeout')

class Cluster:
    def __init__(self):self.processes={}
    def start(self,name,port,*arguments,script='node.py'):
        process=subprocess.Popen([sys.executable,'-u',str(Path(__file__).parent/script),'--port',str(port),*map(str,arguments)],cwd=Path(__file__).parent)
        self.processes[name]=process
        address=('127.0.0.1',port)
        try:wait_until(lambda:rpc(address,{'op':'ping'},.2),10)
        except BaseException:
            self.stop(name);raise
        return address
    def stop(self,name):
        process=self.processes.pop(name,None)
        if process:
            process.terminate()
            try:process.wait(timeout=3)
            except subprocess.TimeoutExpired:process.kill();process.wait()
    def __enter__(self):return self
    def __exit__(self,*args):
        for name in list(self.processes):self.stop(name)
