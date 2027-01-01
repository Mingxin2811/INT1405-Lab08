"""Watch a write and a deletion propagate across five TCP replicas."""
import json
from quorum import QuorumClient
from net import Cluster, free_port, rpc, wait_until


def scenario():
    peers = [('127.0.0.1', free_port()) for _ in range(5)]
    result = {}
    with Cluster() as cluster:
        for i, addr in enumerate(peers):
            cluster.start(str(i), addr[1], '--id', i, '--peers', json.dumps(peers), '--paused')

        def snapshot():
            return [rpc(peer, {'op':'snapshot'}).get('user1') for peer in peers]

        def show(phase):
            rows = snapshot()
            view = ['trống' if not row else 'tombstone' if row['is_tombstone'] else row['value']
                    for row in rows]
            print(f'\n{phase}   S1 đến S5: {view}', flush=True)
            return view

        print('N = 5, NR = 3, NW = 3. Ghi user1 = Bob lên S1, S2, S3.', flush=True)
        client = QuorumClient(peers, 3, 3)
        record = client.write('user1', 'Bob')
        stale = rpc(peers[0], {'op':'snapshot'})
        result['initial'] = show('Trước đồng bộ')
        result['value'] = QuorumClient(list(reversed(peers)), 3, 3).read('user1')
        print(f'Đọc từ S5, S4, S3 nhận được {result["value"]}.', flush=True)
        for peer in peers:
            rpc(peer, {'op':'gossip_enabled', 'enabled':True})
        wait_until(lambda: snapshot() == [record]*5, 18)
        result['written'] = show('Sau đồng bộ')
        tombstone = client.delete('user1')
        wait_until(lambda: snapshot() == [tombstone]*5, 18)
        rpc(peers[4], {'op':'sync', 'records':stale})
        result['deleted'] = show('Sau khi xóa và gửi lại bản cũ cho S5')
        result['after_delete'] = client.read('user1')

        cluster.stop('4')
        cluster.stop('3')
        print('\nDừng S5 và S4. Còn 3 máy.', flush=True)
        result['write_three'] = client.write('alive', 'yes')['value']
        cluster.stop('2')
        print('Dừng thêm S3. Còn 2 máy.', flush=True)
        result['unavailable'] = []
        for action in [lambda: client.read('alive'), lambda: client.write('alive', 'no')]:
            try:
                action()
            except RuntimeError as exc:
                result['unavailable'].append(str(exc))
                print(exc, flush=True)
    return result


if __name__ == '__main__':
    scenario()
