import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('imara_tail', Path(__file__).with_name('watch-events.py'))
tail = importlib.util.module_from_spec(spec);spec.loader.exec_module(tail)

class TailTests(unittest.TestCase):
    def test_only_controlled_dispatch_fields_survive_and_headers_never_do(self):
        secret = 'invalid-private-fixture'
        message = {'event':'github_dispatch','origin':'manual','workflow':'DrApkFile/Imara:attester.yml','ref':'main','status':204,'token':secret}
        raw = {'event':{'request':{'headers':{'Authorization':'Bearer '+secret}}},'logs':[{'message':[json.dumps(message)]}],'exceptions':[{'message':secret}]}
        clean = tail.public_events(raw)
        self.assertEqual(clean[0]['status'],204)
        self.assertNotIn(secret,json.dumps(clean));self.assertNotIn('headers',json.dumps(clean))

    def test_unrelated_logs_and_other_repositories_are_not_captured(self):
        values = ['not json',json.dumps({'event':'other'}),json.dumps({'event':'github_dispatch','origin':'manual','workflow':'other/repo','ref':'main'})]
        self.assertEqual(tail.public_events({'logs':[{'message':values}]}),[])
