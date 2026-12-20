"""Offline feasibility filter. The facilitator makes the pedagogical decision."""
import argparse
import json
import math
import re
from pathlib import Path

LIB = Path(__file__).resolve().parents[1]/'references'/'methods-76.md'

def candidates(best, ksa, minutes, people, parallel, dif, dba, change=0, attempts=1):
    if not dif or len(dif)!=3 or not all(v.strip() for v in dif):
        raise ValueError('Document difficulty, importance and frequency first')
    if dba not in ('D1','D2','B1','B2','A1','A2') or best not in ('B','E','S','T') or ksa not in ('K','KS','SK','S1','S2','A'):
        raise ValueError('Invalid design profile')
    if min(people,parallel,minutes,attempts)<1 or change<0:
        raise ValueError('Invalid capacity')
    book=LIB.read_text(encoding='utf-8')
    result=[]
    for line in book.splitlines():
        if not re.match(r'^\| M\d\d ',line):
            continue
        code,name,levels,goal,time,size=map(str.strip,line.strip('|').split('|'))
        if '★' in name or '🛡' in name or best not in levels or ksa!=goal:
            continue
        if code in ('M01','M25','M37','M53') or (dba.startswith('D') and goal not in ('K','KS')):
            continue
        waves=math.ceil(math.ceil(people/int(size))/parallel)*attempts
        cost=waves*int(time)+(waves-1)*change
        if cost>minutes:
            continue
        body=book.split('### '+code+' · ')[1].split('<a id=')[0]
        result.append(dict(code=code,name=name.split(']')[0][1:],waves=waves,minutes=cost,
            group_size=int(size),purpose=body.split('**الفكرة والهدف** ')[1].splitlines()[0],
            tools=body.split('**التخطيط** ')[1].splitlines()[0].split(' · ')[-1]))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('best','ksa','dba'):
        p.add_argument('--'+key,required=True)
    p.add_argument('--dif',nargs=3,required=True)
    for key in ('minutes','people','parallel'):
        p.add_argument('--'+key,type=int,required=True)
    p.add_argument('--change',type=int,default=0)
    p.add_argument('--attempts',type=int,default=1)
    print(json.dumps(candidates(**vars(p.parse_args())),ensure_ascii=False,indent=2))
