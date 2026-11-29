"""Evidence-only capture of other server events already read by the transport tap."""
from collections import deque
import json
import threading
import unittest

from pokiguard_v2.server_event_evidence import (
    MAX_EVENT_BYTES, SERVER_EVENT_TYPES, TYPES_SEEN_EVENT, project_event_types, project_server_event,
)


def envelope(kind='MATCH_BOSS_ACTION', **payload):
    return dict(type=kind, matchId='M_1', seq=41, matchPayload=dict(dict(cardId=17, actor='AnhLaConChimXinh666',
        ops=[dict(type='STAT_CHANGE', statType='MANA', delta=-160, target='BOSS'),
             dict(type='STAT_CHANGE', statType='HP', delta=-13125, target='AnhLaConChimXinh666')]), **payload))


class ProjectionTests(unittest.TestCase):
    def test_structure_numbers_and_labels_are_kept_and_names_hashed(self):
        record = project_server_event(envelope(), expected_match_id='M_1', raw_sha256='a' * 64).to_dict()
        evidence = record['evidence']
        self.assertEqual('MATCH_BOSS_ACTION', evidence['event_type'])
        self.assertEqual(41, evidence['server_sequence'])
        self.assertEqual(['actor', 'cardId', 'ops'], evidence['payload_keys'])
        ops = evidence['payload']['ops']
        self.assertEqual(-160, ops[0]['delta']); self.assertEqual('MANA', ops[0]['statType'])
        self.assertTrue(evidence['payload']['actor'].startswith('sha256:'))
        self.assertTrue(ops[1]['target'].startswith('sha256:'))
        self.assertNotIn('AnhLaConChimXinh666', json.dumps(record))
        self.assertFalse(record['damage_prediction']); self.assertFalse(record['input_authority'])

    def test_account_names_used_as_keys_are_hashed(self):
        turn_end = dict(type='MATCH_TURN_END', matchId='M_1', matchPayload=dict(srvSeq=5, bossHp=4497167,
            playersStateDelta={'AnhLaConChimXinh666': dict(hp=279513, attack=4621, critRate=8)}))
        record = project_server_event(turn_end, expected_match_id='M_1', raw_sha256='a' * 64).to_dict()
        self.assertNotIn('AnhLaConChimXinh666', json.dumps(record))
        (player,) = record['evidence']['payload']['playersStateDelta'].values()
        self.assertEqual(279513, player['hp']); self.assertEqual(8, player['critRate'])
        self.assertEqual(4497167, record['evidence']['payload']['bossHp'])

    def test_other_types_or_matches_are_not_projected(self):
        self.assertIsNone(project_server_event(envelope('MATCH_MOVE_RES'), expected_match_id='M_1', raw_sha256='a'))
        self.assertIsNone(project_server_event(envelope(), expected_match_id='M_2', raw_sha256='a'))
        self.assertEqual({'MATCH_BOSS_ACTION', 'MATCH_SKILL_CAST', 'MATCH_TURN_END'}, set(SERVER_EVENT_TYPES))

    def test_large_payloads_stay_bounded(self):
        big = envelope(blob=[dict(index=i, text='x' * 200) for i in range(5000)])
        capture = project_server_event(big, expected_match_id='M_1', raw_sha256='a' * 64)
        self.assertLessEqual(len(capture.payload_json.encode()), MAX_EVENT_BYTES)
        deep = envelope(nest={'a': {'b': {'c': {'d': {'e': 1}}}}})
        self.assertIsNotNone(project_server_event(deep, expected_match_id='M_1', raw_sha256='a' * 64))

    def test_type_histogram_record(self):
        evidence = project_event_types('M_1', {'MATCH_MOVE_RES': 3, 'MATCH_TURN_END': 1}).to_dict()['evidence']
        self.assertEqual(TYPES_SEEN_EVENT, evidence['event_type'])
        self.assertEqual({'MATCH_MOVE_RES': 3, 'MATCH_TURN_END': 1}, evidence['types'])


class TapHookTests(unittest.TestCase):
    def tap(self):
        from tools.dispatcher_qte_result_tap import DispatcherTransportTap
        tap = object.__new__(DispatcherTransportTap)
        tap._lock = threading.Lock(); tap._pending_combat_outcomes = deque(); tap._dropped_combat_outcomes = 0
        tap._server_event_match = None; tap._server_event_keys = set(); tap._server_event_types = {}
        return tap

    def test_each_queued_event_is_noted_once_with_a_first_seen_histogram(self):
        tap = self.tap()
        for _ in range(3):  # the queue is re-read on every poll
            tap._note_server_event('M_1', ('M_1', 1, 2, b'x'), envelope(), b'x')
            tap._note_server_event('M_1', ('M_1', 3, 4, b'y'), envelope('MATCH_MOVE_RES'), b'y')
        kinds = [capture.to_dict()['evidence']['event_type'] for _, capture in tap._pending_combat_outcomes]
        self.assertEqual([TYPES_SEEN_EVENT, 'MATCH_BOSS_ACTION', TYPES_SEEN_EVENT], kinds)
        self.assertEqual({'MATCH_BOSS_ACTION': 1, 'MATCH_MOVE_RES': 1}, tap._server_event_types)
        tap._note_server_event('M_2', ('M_2', 1, 2, b'x'), dict(envelope(), matchId='M_2'), b'x')
        self.assertEqual({'MATCH_BOSS_ACTION': 1}, tap._server_event_types)

    def test_a_projection_failure_never_escapes(self):
        tap = self.tap()
        tap._note_server_event('M_1', ('M_1', 1, 2, b'x'), dict(type='MATCH_TURN_END', matchId='M_1',
            matchPayload={'value': float('nan')}), b'x')
        tap._lock = None  # even a broken tap state cannot raise into the capture loop
        tap._note_server_event('M_1', ('M_1', 5, 6, b'z'), envelope(), b'z')


if __name__ == '__main__':
    unittest.main()
