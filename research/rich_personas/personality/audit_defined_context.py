"""Check paired inputs, durable receipts and exact final texts without inference."""
import argparse
import hashlib
import json
from pathlib import Path

from rich_pipeline import StageRunner, parse_json
from rich_writer_interface import normalize_prose


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,required=True)
    args=ap.parse_args();root=args.run;manifest=read(root/'manifest.json');cases=read(root/'cases.json')
    checks=0
    def require(value):
        nonlocal checks
        if not value:raise ValueError('Audit assertion failed at check '+str(checks+1))
        checks+=1
    for directory,group in [('source_snapshot','source_hashes'),('code_snapshot','source_code_hashes')]:
        for name,digest in manifest[group].items():require(sha(root/directory/name)==digest)
    usage={'prompt_tokens':0,'completion_tokens':0,'total_tokens':0};calls=[];profile_hashes={}
    for arm in ('sketch','defined'):
        target=root/'arms'/arm
        profiles=list(map(json.loads,(target/'profiles.jsonl').read_text().splitlines()))
        require([p['id'] for p in profiles]==[c['id'] for c in cases])
        require(read(target/'failures.json')==[])
        profile_hashes['control' if arm=='sketch' else 'personality']=sha(target/'profiles.jsonl')
        for case,profile in zip(cases,profiles):
            ident=case['id'];prior=case['source_profile'];folder=target/'stages'/ident
            for key in ('base','initial_components','selected_components','established_work','work_record','believability','editor'):
                require(profile[key]==prior[key])
            require(profile['narrative_selection']['anchors']==prior['narrative_selection']['anchors'])
            first=read(folder/'life.attempt1.json')['receipt']['request']
            require(first['messages'][0]['content']==case['arms'][arm]['system'])
            require(json.loads(first['messages'][1]['content'])==case['arms'][arm]['payload'])
            require(not list(folder.glob('temperament*')) and not list(folder.glob('work*')))
            for stage in ('life','prose'):
                final=read(folder/(stage+'.json'))
                attempts=final['validation_attempts']
                require(attempts[-1]['errors']==[])
                require(len(attempts)<= (2 if stage=='life' else 1))
                for validation in attempts:
                    number=validation['attempt'];path=folder/(stage+'.attempt'+str(number)+'.json')
                    envelope=read(path);receipt=envelope['receipt'];request=receipt['request']
                    StageRunner.validate_saved_attempt(folder,ident,stage,number,envelope,require=True)
                    require(request['model']==manifest['model'] and request['temperature']==.7 and request['max_tokens']==8192)
                    require(not receipt.get('transport_errors'))
                    for key in usage:usage[key]+=receipt['usage'][key]
                    calls.append({'arm':arm,'id':ident,'stage':stage,'attempt':number,
                                  'receipt_sha256':sha(path),'usage':receipt['usage']})
                if stage=='prose':
                    raw=parse_json(receipt['text'])
                    require(raw==final['result'])
                    require(normalize_prose(raw)=={k:profile[k] for k in ('texts','skills_and_expertise_list','hobbies_and_interests_list')})
                else:require(final['result']==profile['life_record'])
    require(len(calls)<=18)
    output={'checks_passed':checks,'new_calls':len(calls),'new_usage':usage,
            'profile_hashes':profile_hashes,'calls':calls,'source_inference_recounted':False,
            'quality_claim':'No literary acceptance follows from this execution audit.'}
    (root/'input_receipt_audit.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({k:output[k] for k in ('checks_passed','new_calls','new_usage')}))


if __name__=='__main__':main()
