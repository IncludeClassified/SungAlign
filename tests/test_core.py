import json
import math
import unittest
import numpy as np
from stemwise_engine.decoder import align_tokens
from stemwise_engine.lyrics_alignment import build_lexical_occurrence_mapping, lexical_mapping_identity
from stemwise_engine.lyrics_tokenization import display_words, lexical_authority_sha256
from stemwise_engine.vocal_release_transition import extract, decide
from stemwise_engine.common import parse_strict_json_bytes
from stemwise_engine.song_enrichment_v2 import validate_lyrics
from stemwise_engine.contract import ContractError
from stemwise_engine.alignment_phases import ordered_endpoint_candidate_path


class CoreTests(unittest.TestCase):
    def test_held_token_and_repeated_occurrence(self):
        p=[[-3,-.1,-3],[-3,-.1,-3],[-.1,-3,-3],[-3,-.1,-3],[-3,-3,-.1],[-.1,-3,-3]]
        r=align_tokens(p,[1,1,2],frame_ms=50)
        self.assertEqual([(x["startMs"],x["endMs"]) for x in r["tokens"]],[(0,100),(150,200),(200,250)])
        self.assertGreaterEqual(r["completePathLogProbability"],r["bestPathLogProbability"])
        self.assertTrue(all(t["status"]=="estimated" for t in r["tokens"]))

    def test_log_weight_normalization_bounds_partition(self):
        r=align_tokens([[0,0],[0,0]],[1],frame_ms=10)
        self.assertAlmostEqual(math.exp(r["completePathLogProbability"]),.75)
        self.assertAlmostEqual(math.exp(r["bestPathLogProbability"]),.25)
        normalized=np.full((2,2),-math.log(2))
        self.assertEqual(r,align_tokens(normalized,[1],frame_ms=10))
        extreme=np.full((2,2),-1e300)
        self.assertEqual(r,align_tokens(extreme,[1],frame_ms=10))

    def test_impossible_targets_never_dropped(self):
        with self.assertRaises(ValueError): align_tokens([[-.1,-3],[-3,-.1]],[1,1],frame_ms=20)
        for bad in (float('nan'), float('inf'), .5):
            with self.assertRaises(ValueError): align_tokens([[bad,-1]],[1],frame_ms=10)

    def test_multilingual_repeats_and_utf16(self):
        for lang,text in [('ar','أمل جديد'),('tr','ışık bugün'),('en','bright day'),('ja','光')]:
            original={'kind':'original','format':'plain','id':'original','language':lang,'text':text}
            m=build_lexical_occurrence_mapping('abcdefghijk',original,[0,0])
            a,b=m['performedOccurrences']
            self.assertNotEqual(a['occurrenceId'],b['occurrenceId'])
            self.assertEqual([w['authorityWordId'] for w in a['words']],[w['authorityWordId'] for w in b['words']])
            self.assertNotEqual(a['words'][0]['occurrenceWordId'],b['words'][0]['occurrenceWordId'])
            self.assertEqual(lexical_mapping_identity(m),lexical_mapping_identity(build_lexical_occurrence_mapping('abcdefghijk',original,[0,0])))
        self.assertEqual(display_words('😀 أمل')[0],(3,6,'أمل'))

    def test_canonical_equivalent_authority(self):
        a={'kind':'original','format':'plain','id':'original','language':'ar','text':'أمل'}
        self.assertEqual(lexical_authority_sha256(a),lexical_authority_sha256(dict(a,text='ا\u0654مل')))
        self.assertNotEqual(lexical_authority_sha256(a),lexical_authority_sha256(dict(a,text='عمل')))

    def test_explicit_ambiguous_release(self):
        fs=16000
        t=np.arange(fs*2)/fs
        tone=np.sin(2*np.pi*200*t)
        v=tone*((t>=.2)&(t<1.1))
        zero=np.zeros_like(v)
        features=extract(v,zero,fs,0)
        end=decide(features,400,700,1100)
        self.assertIsNotNone(end)
        self.assertLess(abs(end-1100),50)
        self.assertIsNone(decide(extract(v,v,fs,0),400,700,1100))
        self.assertIsNone(decide(features,400,700,1100,following_phone_ms=1050))

    def test_lyrics_contract_accepts_source_rejects_invalid(self):
        track={"kind":"original","id":"original","language":"en","format":"plain","text":"bright day","source":{"name":"synthetic"}}
        self.assertEqual(validate_lyrics({"status":"complete","tracks":[track]})["tracks"][0],track)
        for invalid in (dict(track,source={}),dict(track,language="bad!"),dict(track,lines=[])):
            with self.assertRaises(ContractError): validate_lyrics({"status":"complete","tracks":[invalid]})

    def test_strict_json(self):
        for bad in (b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":1e999}',b'\xef\xbb\xbf{}'):
            with self.assertRaises(ValueError): parse_strict_json_bytes(bad)

    def test_ordered_candidates(self):
        opt=[[({'startMs':0,'endMs':200},'a'),({'startMs':0,'endMs':100},'b')],
             [({'startMs':150,'endMs':300},'a')]]
        self.assertEqual(ordered_endpoint_candidate_path(opt)[0][1],'b')
        self.assertIsNone(ordered_endpoint_candidate_path([opt[0][:1],opt[1]]))


if __name__=="__main__":
    unittest.main()
