"""Final dashboard service, separate from the archived agent API."""
import os,threading,time
from . import app,workflow
from .store import init
from .transport import serve

def public_incident(incident):
    return {key:value for key,value in incident.items() if key not in ('tools','payload')}


def handle(action,p):
    with app.LOCK:
        if action=='health':return {'ok':True,'edition':'resq_final','mode':workflow.MODE}
        if action=='state':
            state=app.handle('state',p)
            state.pop('audit',None)
            state['incidents']=[public_incident(incident) for incident in state['incidents']]
            return {**state,'simulation':workflow.state()}
        if action=='scene':return workflow.scene(p)
        if action=='focus':return workflow.focus(p)
        if action=='approve':
            with workflow.db() as c:
                incident=workflow.get(c,p['id'])
                reset=c.execute("""SELECT 1 FROM sim_jobs WHERE zone=? AND status IN ('queued','running')
                    AND json_extract(payload,'$.discard.id')=?""",(incident['zone'],p['id'])).fetchone()
                if reset:raise ValueError('Wait for the confirmed scene reset to finish')
        if action=='edit_services':return public_incident(workflow.edit_services(p))
        if action=='begin_response':return workflow.begin_operation(p)
        if action=='sim_heartbeat':return workflow.heartbeat(p)
        if action=='sim_poll':return workflow.poll(p)
        if action=='sim_ack':return workflow.ack(p)
        if action=='close':workflow.close_guard(p)
        if action in ('new','reassess') and workflow.MODE!='offline':
            if action=='new' or 'kind' in p:raise ValueError('Use actual live camera input in Gazebo mode')
        if action=='observe' and isinstance(p.get('started_at'),(int,float)):
            with workflow.db() as c:
                scene=c.execute("SELECT max(finished) FROM sim_jobs WHERE zone=? AND action='scene' AND status='done'",(p.get('zone'),)).fetchone()[0]
                if scene and p['started_at']<scene:
                    return {'status':'discarded','reason':'Camera window began before the scene command completed'}
        result=app.handle(action,p)
        if action=='approve' and p.get('start_response') is True and result.get('source')=='gazebo':
            try:workflow.begin_operation({'id':result['id'],'revision':result['revision'],'confirm':True})
            except ValueError as e:result['response_warning']=str(e)
        if isinstance(result,dict) and 'id' in result:
            return public_incident(result)
        return result

def loop():
    while True:
        try:
            with app.LOCK:workflow.tick()
        except Exception as e:print('Workflow paused:',repr(e),flush=True)
        time.sleep(.5)

def main():
    init();workflow.init_workflow();threading.Thread(target=loop,daemon=True).start();serve(int(os.environ.get('RESQ_PORT','8765')),handle)
if __name__=='__main__':main()
