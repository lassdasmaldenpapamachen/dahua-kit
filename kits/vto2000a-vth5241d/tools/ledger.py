#!/usr/bin/env python3
"""Append evidence to a private installation ledger; no device actions."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
from profile import require, save
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('file');parser.add_argument('action',choices=['add'])
parser.add_argument('--stage',choices=['profile','backup','stock','build','probe','flash','provision','ha','remote','acceptance'],required=True)
parser.add_argument('--device',choices=['site','sw','ne','r1','r2','r3'],required=True)
parser.add_argument('--status',choices=['prepared','built','installed','automatic_verified','human_verified','failed','pending'],required=True)
parser.add_argument('--evidence',required=True);parser.add_argument('--note',required=True);parser.add_argument('--human-answer')
args=parser.parse_args();path=Path(args.file)
state=json.loads(path.read_text()) if path.exists() else {'schema_version':1,'events':[]}
require(state['schema_version']==1,'Unsupported ledger')
evidence=Path(args.evidence);require(evidence.is_file(),'Evidence file must exist')
require(args.status!='human_verified' or bool(args.human_answer),'Human verification needs actual user answer')
state['events'].append({'stage':args.stage,'device':args.device,'status':args.status,
 'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'note':args.note,
 'evidence':str(evidence),'sha256':hashlib.sha256(evidence.read_bytes()).hexdigest(),'human_answer':args.human_answer})
save(path,state);print('Appended event',len(state['events']))
