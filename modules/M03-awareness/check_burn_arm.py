"""Portal exports must match CI Bicep builds, excluding compiler metadata."""
import json
from pathlib import Path


def normalize(obj):
    if isinstance(obj,dict):
        return {k:normalize(v) for k,v in obj.items() if k!='_generator'}
    if isinstance(obj,list):
        return [normalize(v) for v in obj]
    return obj


if __name__=='__main__':
    for name in ('burn','burn-foundation'):
        a,b=[normalize(json.loads(Path(folder,name+'.json').read_text())) for folder in ('compiled','portal')]
        if a!=b:
            raise ValueError(f'{name} portal export differs from Bicep')
