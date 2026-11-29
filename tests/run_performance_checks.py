"""Paired release measurements on the same runner, using production code in both revisions."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import traceback

ROOT=Path(__file__).resolve().parents[1]

def run(args,cwd=ROOT,env=None):
    result=subprocess.run([str(a) for a in args],cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
    print(result.stdout,end='')
    if result.returncode:raise RuntimeError(f'command failed: {args}\n{result.stdout[-2800:]}')
    return result.stdout


def report(root,env):
    env=env.copy();env['OXIDE_PERF_REVISION']=str(root.resolve())
    text=run(['cargo','test','--locked','--release','--test','internal','performance_report','--','--ignored','--nocapture','--test-threads=1'],cwd=root,env=env)
    stamp=re.search(r'PERF_BUILD=(.*)',text)
    manifest=re.search(r'PERF_MANIFEST=(.*)',text)
    if stamp is None or manifest is None or Path(stamp.group(1).strip()).resolve()!=root.resolve() or Path(manifest.group(1).strip()).resolve()!=root.resolve():
        raise RuntimeError(f'Performance binary came from the wrong source tree: expected {root}, stamp={stamp}, manifest={manifest}')
    rows={}
    for name,count,allocs,bytes_,time in re.findall(r'PERF (\w+): iterations=(\d+) allocations=(\d+) bytes=(\d+) ns_per_op=([\d.]+)',text):
        rows[name]={'iterations':int(count),'allocations':int(allocs),'bytes':int(bytes_),'ns_per_op':float(time)}
    if len(rows)!=5:raise RuntimeError('Performance harness did not emit all five workload metrics')
    return rows


def checks(baseline):
    directory=ROOT/'target/performance';directory.mkdir(parents=True,exist_ok=True)
    env=os.environ.copy();env['CARGO_TARGET_DIR']=str(directory/'build')
    with tempfile.TemporaryDirectory(prefix='oxide-perf-',dir=ROOT/'target') as scratch:
        base=Path(scratch)/'baseline'
        run(['git','fetch','--depth=1','origin',baseline])
        run(['git','worktree','add','--detach',base,baseline])
        try:
            shutil.copyfile(ROOT/'tests/perf_allocator.rs',base/'tests/perf_allocator.rs')
            shutil.copyfile(ROOT/'tests/internal/world_performance.rs',base/'tests/internal/world_performance.rs')
            with (base/'tests/internal.rs').open('a') as output:
                output.write('\n#[path="perf_allocator.rs"]\npub(crate) mod perf_allocator;\n')
            with (base/'tests/internal/world.rs').open('a') as output:
                output.write('\n#[path="world_performance.rs"]\nmod performance;\n')
            shutil.copytree(ROOT/'shaders/compiled',base/'shaders/compiled',dirs_exist_ok=True)
            before=report(base,env)
            # Cargo package names/output paths can collide across worktrees in a
            # shared target directory. Keep dependency artifacts, but remove the
            # measured package before switching source roots. The compile-time
            # revision marker above independently detects stale binary reuse.
            run(['cargo','clean','--release','-p','oxide'],env=env)
            after=report(ROOT,env)
        finally:
            run(['git','worktree','remove','--force',base])
    result={'baseline':baseline,'head':run(['git','rev-parse','HEAD']).strip(),'before':before,'after':after}
    (directory/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    lines=['# Release CPU performance comparison','',f'Baseline: `{baseline}`. Both revisions ran on the same Windows runner. Timings are informational; allocation budgets are deterministic.','',
           '| Workload | Before allocations | After allocations | Before MiB allocated | After MiB allocated | Before us/op | After us/op |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    summary=[]
    for name,old in before.items():
        new=after[name]
        lines.append(f"| {name} ({new['iterations']} ops) | {old['allocations']} | {new['allocations']} | {old['bytes']/1048576:.3f} | {new['bytes']/1048576:.3f} | {old['ns_per_op']/1000:.2f} | {new['ns_per_op']/1000:.2f} |")
        summary.append(f"{name}: alloc {old['allocations']}->{new['allocations']}, us {old['ns_per_op']/1000:.2f}->{new['ns_per_op']/1000:.2f}")
        if new['allocations']!=0:raise RuntimeError(f"Steady-state allocation budget failed: {name}: {new}")
    text='\n'.join(lines)+'\n';(directory/'comparison.md').write_text(text);print(text)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as output:output.write(text)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as output:output.write('summary='+' | '.join(summary)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',required=True);args=parser.parse_args()
    try:checks(args.baseline)
    except Exception as error:
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as output:output.write('detail='+str(error).replace('\n',' | ')[-2500:]+'\n')
        traceback.print_exc();sys.exit(1)
