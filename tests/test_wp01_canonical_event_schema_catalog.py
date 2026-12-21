import unittest
from jsonschema import Draft202012Validator
from host.clea_host.contracts.catalog import build_default_event_schema_registry
from host.clea_host.infrastructure.schema.registry import EventSchemaRegistryError
class CanonicalEventSchemaCatalogTests(unittest.TestCase):
 def test_catalog_counts(self):
  r=build_default_event_schema_registry(); es=list(r._schemas.values()); self.assertEqual(len(es),80); self.assertEqual(sum(x.entry.write_allowed for x in es),72); self.assertEqual(sum(x.entry.read_allowed and not x.entry.write_allowed for x in es),8)
 def test_all_schemas_are_draft_2020_12(self):
  for x in build_default_event_schema_registry()._schemas.values(): Draft202012Validator.check_schema(x.schema)
 def test_historical_versions_read_only(self):
  r=build_default_event_schema_registry()
  for n in ('policy.evaluated','policy.denied','policy.candidate_eligible','result.received','result.normalized','result.verification_passed','result.verification_failed','evidence.registered'):
   r.get(n,1)
   with self.assertRaises(EventSchemaRegistryError): r.get(n,1,for_write=True)
 def test_current_versions_writable(self):
  r=build_default_event_schema_registry()
  for n in ('policy.evaluated','policy.denied','policy.candidate_eligible','result.received','result.normalized','result.verification_passed','result.verification_failed'): r.get(n,2,for_write=True)
  r.get('evidence.registered',2,for_write=True)
 def test_first_attempt_schema_allows_absent_previous_attempt(self):
  schema=build_default_event_schema_registry().get('execution.attempt_created',1,for_write=True).schema
  Draft202012Validator(schema).validate({'attempt_no':1,'transaction_id':'txn_first_attempt'})

 def test_start_failed_constants(self):
  s=build_default_event_schema_registry().get('execution.start_failed',1).schema; good={'evidence_id':'evidence-1','reason_code':'PROCESS_CREATE_FAILED','side_effect_status':'not_started','observed_at_utc':'2026-12-17T00:00:00.000Z'}; Draft202012Validator(s).validate(good)
  with self.assertRaises(Exception): Draft202012Validator(s).validate({**good,'side_effect_status':'unknown'})



 def test_manifest_digest_matches_pinned_value(self):
  import hashlib, json
  from importlib import resources
  from host.clea_host.domain.immutable_json import ImmutableJsonObject
  from host.clea_host.infrastructure.jcs_canonicalizer import Rfc8785Canonicalizer
  raw=resources.files("host.clea_host.contracts").joinpath("events/manifest.json").read_bytes()
  actual=hashlib.sha256(Rfc8785Canonicalizer().canonicalize(ImmutableJsonObject(json.loads(raw)))).hexdigest()
  from host.clea_host.contracts.catalog import EXPECTED_MANIFEST_SHA256
  self.assertEqual(actual, EXPECTED_MANIFEST_SHA256, f"ACTUAL_MANIFEST_SHA256={actual}")



 def test_every_schema_digest_matches_manifest(self):
  import hashlib, json
  from importlib import resources
  from host.clea_host.domain.immutable_json import ImmutableJsonObject
  from host.clea_host.infrastructure.jcs_canonicalizer import Rfc8785Canonicalizer
  package=resources.files("host.clea_host.contracts")
  manifest=json.loads(package.joinpath("events/manifest.json").read_bytes())
  canon=Rfc8785Canonicalizer(); mismatches=[]
  for entry in manifest["entries"]:
   schema=json.loads(package.joinpath(entry["schema_resource_path"]).read_bytes())
   actual=hashlib.sha256(canon.canonicalize(ImmutableJsonObject(schema))).hexdigest()
   if actual != entry["schema_sha256"]: mismatches.append({"path":entry["schema_resource_path"],"actual":actual})
  self.assertEqual(mismatches, [], f"SCHEMA_DIGEST_MISMATCHES={json.dumps(mismatches,sort_keys=True)}")

if __name__=='__main__': unittest.main()
