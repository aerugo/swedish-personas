"""Resume unstarted matched jobs from frozen code after a graceful scheduler stop."""
import inspect,json
from pathlib import Path
import matched_three_models_run as run

def main():
    run.frozen()
    starts=list((run.RUN/'arms').glob('*/timings/*.start.json'))
    for p in starts:
        terminal=p.with_name(p.name.replace('.start.json','.json'))
        assert terminal.exists(),'Prior worker not yet terminal; wait, do not redispatch: '+str(p)
    code=inspect.getsource(run.run)
    old="""        if target.exists():return {'arm':key,'id':row['id'],'status':'complete_cached'}
        if timing.exists():raise ValueError('Terminal/uncertain job already recorded; explicit recovery required')"""
    new="""        if timing.exists():return read(timing)
        assert not target.exists(), 'Profile without its timing receipt'
        assert not (arm/'timings'/(row['id']+'.start.json')).exists(), 'Prior request may still be running'"""
    assert old in code
    code=code.replace(old,new)
    manifest={'policy':'frozen-unstarted-job-resume-0.1','resume_script_sha256':run.sha(__file__),
        'original_runner_sha256':run.sha(run.__file__),'terminal_jobs_adopted':len(starts),
        'new_calls':'Only jobs that have no prior start marker; preserve successes and failures.',
        'scheduling':'Same matched-person batches, three model workers, one active job per model.',
        'statistical_draw_changed':False,'created_utc':run.utc()}
    run.pipeline.write_fixed_json(run.RUN/'frozen_resume.json',manifest)
    exec(compile(code,__file__,'exec'),run.__dict__)
    run.run()
if __name__=='__main__':main()
