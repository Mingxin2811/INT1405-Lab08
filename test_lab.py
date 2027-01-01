import unittest
from quorum import QuorumClient,Replica
from demo import scenario

class QuorumTests(unittest.TestCase):
    def test_network_quorum_gossip_and_failures(self):
        result = scenario()
        self.assertEqual(result['initial'], ['Bob']*3 + ['trống']*2)
        self.assertEqual(result['value'], 'Bob')
        self.assertEqual(result['written'], ['Bob']*5)
        self.assertEqual(result['deleted'], ['tombstone']*5)
        self.assertIsNone(result['after_delete'])
        self.assertEqual(result['write_three'], 'yes')
        self.assertEqual(result['unavailable'], ['read quorum unavailable: 2/3',
                                                 'write quorum unavailable: 2/3'])

    def test_duplicate_voters_and_noninteger_votes(self):
        with self.assertRaises(ValueError):
            QuorumClient([('localhost', 1)]*5, 3, 3)
        with self.assertRaises(ValueError):
            QuorumClient([('localhost', i) for i in range(5)], 3.5, 3)

    def test_gossip_enabled_by_default_with_two_second_interval(self):
        replica = Replica(0, [])
        self.assertTrue(replica.gossip_enabled)
        self.assertEqual(replica.interval, 2)

    def test_invalid_quorums(self):
        for nr,nw in [(2,2),(3,2),(0,5)]:
            with self.assertRaises(ValueError):QuorumClient([('localhost',i) for i in range(5)],nr,nw)
    def test_lock_excludes_gossip_and_other_writers(self):
        r=Replica(0,[])
        self.assertTrue(r.dispatch({'op':'lock','key':'x','tx':'a','mode':'write'})['granted'])
        self.assertFalse(r.dispatch({'op':'lock','key':'x','tx':'b','mode':'read'})['granted'])
        r.dispatch({'op':'sync','records':{'x':{'value':7,'version':[8,'peer'],'is_tombstone':False}}})
        self.assertEqual(r.records,{})

if __name__=='__main__':unittest.main()
