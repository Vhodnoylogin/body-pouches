"""Disposable potion fixture with explicit VRIK slot and mouth clearance."""
import copy
import re
import uuid
from .runtime_items import tag, identity

ACTION='create_fixture_runtime_potion'
REQUIREMENT='New ALCH base form with full runtime ID >=0xFF000000; a new REFR of static ALCH is insufficient'
PLACEMENT='settled reachable surface away from pouch and mouth'


READS = set()
ACTIONS = {ACTION}
EDITIONS = ('vr',)


def validate(operation,req):
    if req.get('action')!=ACTION:return False
    if operation!='object.perform' or set(req)!={'action','runtimeItemTag','referenceTag','templateItem',
            'quantityItems','sourceFilePolicy','creationRequirement','placement'}:
        raise ValueError('Runtime potion factory requires explicit complete contract')
    tag(req['runtimeItemTag']);tag(req['referenceTag'])
    form=req['templateItem']
    if (not isinstance(form,dict) or set(form)!={'plugin','localId','type'} or form['type']!='ALCH' or
            not isinstance(form['plugin'],str) or not re.fullmatch(r'[A-Za-z0-9 _.-]+\.(esm|esp)',form['plugin'],re.I) or
            not isinstance(form['localId'],str) or not re.fullmatch(r'[0-9a-fA-F]{1,6}',form['localId'])):
        raise ValueError('Static ALCH template plugin/local identity required')
    if (type(req['quantityItems']) is not int or req['quantityItems']!=1 or
            req['sourceFilePolicy'] not in ('absent','inherited-template-file') or
            req['creationRequirement']!=REQUIREMENT or req['placement']!=PLACEMENT):
        raise ValueError('Unsupported runtime creation/source/placement contract')
    return True


def perform(b,req):
    state=b.s.state;name=req['runtimeItemTag'];records=state.setdefault('runtimeItems',{})
    if name in records or name in state.get('invalidatedRuntimeItemTags',[]) or len(records)>=16:
        raise ValueError('Runtime item tag already attempted/invalidated or bound16 reached; no replay')
    # Placement is checked before allocating an engine form. A generic placement
    # provider must establish actual loaded pouch/mouth exclusion, not an alias.
    from .body_scene import plan_placement
    plan_placement(b,req['placement'])
    template=b.resolve(req['templateItem']);identity(b,template)
    owner=state.setdefault('nativeFixtureOwner',uuid.uuid4().hex);command=uuid.uuid4().hex
    entry={'status':'creating','game':copy.deepcopy(state['game']),
           'worldGeneration':state.get('ownedWorldGeneration',0),'command':command,'owner':owner,
           'request':copy.deepcopy(req)}
    records[name]=entry;b.s.save();b.s.log('platform-runtime-item-intent',tag=name,entry=entry,mutationReplayAllowed=False)
    response=b.call('runtime_fixture',{'action':'create_runtime_potion','templateFormId':template,
                    'sourceFilePolicy':req['sourceFilePolicy'],'owner':owner,'command':command,
                    'timeoutMs':max(1,min(5000,int(b.remaining()*1000)))})
    if response.get('status')!='completed' or response.get('owner')!=owner or response.get('command')!=command:
        raise ValueError('Native runtime creation receipt unavailable; do not replay')
    observed=identity(b,response.get('item',{}).get('runtimeId',''))
    if (observed!=response['item'] or observed.get('formType')!='ALCH' or observed['runtimeCreated'] is not True or
            observed['sourceFilePolicy']!=req['sourceFilePolicy'] or int(observed['runtimeId'],16)==int(template,16)):
        raise ValueError('Actual runtime ALCH identity/source differs from requested fixture')
    entry.update(status='completed',item=observed);b.s.save()
    # The reference creation remains a separate once-only ordinary engine action.
    reference=b.mutate({'action':'create_fixture_reference','item':{'runtimeItemTag':name,'type':'ALCH'},
        'referenceTag':req['referenceTag'],'quantityItems':1,'placement':req['placement']})
    b.s.log('platform-runtime-item-created',tag=name,entry=entry,reference=reference)
    return reference
