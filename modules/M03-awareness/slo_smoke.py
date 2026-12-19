"""Import the classic dashboard into disposable Grafana without querying Azure."""
from grafana_smoke import call
from slo_views import generate


if __name__=='__main__':
    dashboard=generate()['grafana.slo.json']
    dashboard.pop('__inputs')
    dashboard['uid']='aarm-slo-ci'
    for panel in dashboard['panels']:
        panel['datasource']=dict(type='grafana-azure-monitor-datasource',uid='offline')
    call('/dashboards/db',dict(dashboard=dashboard,overwrite=False))
    saved=call('/dashboards/uid/aarm-slo-ci')['dashboard']
    assert len(saved['panels'])==5
    assert all(p['type']=='table' and 'Burn24h' in p['targets'][0]['azureLogAnalytics']['query']
               for p in saved['panels'])
    print('Five SLO tables imported and read back. No live queries.')
