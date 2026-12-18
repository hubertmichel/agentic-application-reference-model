"""Synthetic logic tests; not Azure deployment evidence."""
import importlib.util
from pathlib import Path
from copy import deepcopy
spec=importlib.util.spec_from_file_location('profile',Path(__file__).with_name('check-profile.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
apps=[]
for n in sorted(m.NAMES):
    c,r=(1,2) if n in {'postgres','eventbus'} else (.5,1)
    apps.append({'type':'Microsoft.App/containerApps','appName':n,'minReplicas':1,'maxReplicas':1,
                 'minReplicasSource':'literal','maxReplicasSource':'literal',
                 'externalIngress':n in {'webapp','identity-api','mobile-bff'},
                 'containers':[{'cpu':c,'memory':f'{r}Gi','cpuSource':'literal','memorySource':'literal'}]})
i={'templates':[{'resources':apps}]}
result=m.validate(i)
assert result['max_vcpu']==7.5 and result['max_memory_gib']==15
for key, value in [('maxReplicas',2),('maxReplicasSource','parameter-default:literal'),('appName','unreviewed-app')]:
    bad=deepcopy(i);bad['templates'][0]['resources'][0][key]=value
    try: m.validate(bad);raise AssertionError('unsafe plan accepted')
    except ValueError: pass
print('4 bounded profile logic tests passed')
