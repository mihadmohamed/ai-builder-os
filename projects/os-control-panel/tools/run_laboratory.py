"""Codex-native deterministic laboratory adapter; never invokes a model."""
import argparse
import json
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]/'src'), str(Path(__file__).resolve().parents[3])]
from laboratory import Laboratory, Spec


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project')
    parser.add_argument('action',choices=('seal','evaluate','inspect','prepare-adoption','retain-learning'))
    parser.add_argument('--spec',help='Private specification JSON; sealing requires its exact approved digest.')
    parser.add_argument('--id',help='Sealed specification identity')
    args=parser.parse_args()
    lab=Laboratory(args.project)
    if args.action=='seal':
        if not args.spec:parser.error('--spec required')
        value={'spec_id':lab.seal(Spec.model_validate_json(Path(args.spec).read_text()))}
    elif args.action=='inspect':value=lab.projection()
    else:
        if not args.id:parser.error('--id required')
        value={'evaluate':lab.evaluate,'prepare-adoption':lab.prepare_adoption,'retain-learning':lab.retain_learning}[args.action](args.id)
        if hasattr(value,'model_dump'):value=value.model_dump(mode='json')
    print(json.dumps(value,indent=2))

if __name__=='__main__':main()
