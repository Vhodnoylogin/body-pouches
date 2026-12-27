import unittest
from unittest.mock import patch
from test_runtime_items import Backend
from skyrim_autotest import potion_fixture as domain, runtime_items, platform


class PotionFixtureTests(unittest.TestCase):
    def test_runtime_selector_and_factory_require_exact_native_contract(self):
        req={'action':domain.ACTION,'runtimeItemTag':'crafted','referenceTag':'seed',
             'templateItem':{'plugin':'Skyrim.esm','localId':'03EADD','type':'ALCH'},'quantityItems':1,
             'sourceFilePolicy':'absent','creationRequirement':domain.REQUIREMENT,'placement':domain.PLACEMENT}
        platform.validate({'operation':'object.perform','request':req})
        for change in ({'quantityItems':True},{'sourceFilePolicy':'guess'},{'creationRequirement':'REFR only'}):
            with self.assertRaises(ValueError):domain.validate('object.perform',dict(req,**change))
        for value in ({'runtimeItemTag':'crafted','type':'WEAP'},{'runtimeItemTag':'crafted','type':'ALCH','plugin':'X.esp'}):
            with self.assertRaises(ValueError):runtime_items.selector(value)

    def test_uncertain_allocation_retains_intent_and_never_replays(self):
        req={'action':domain.ACTION,'runtimeItemTag':'crafted','referenceTag':'seed',
             'templateItem':{'plugin':'Skyrim.esm','localId':'03EADD','type':'ALCH'},'quantityItems':1,
             'sourceFilePolicy':'absent','creationRequirement':domain.REQUIREMENT,'placement':domain.PLACEMENT}
        b=Backend();b.resolve=lambda spec:'0x0003EADD';calls=[]
        def call(*args):calls.append(args);raise TimeoutError('native allocation outcome uncertain')
        b.call=call
        with patch('skyrim_autotest.body_scene.plan_placement'),patch.object(domain,'identity',return_value={}):
            with self.assertRaises(TimeoutError):domain.perform(b,req)
            with self.assertRaisesRegex(ValueError,'already attempted'):domain.perform(b,req)
        self.assertEqual(len(calls),1);self.assertEqual(b.s.state['runtimeItems']['crafted']['status'],'creating')


if __name__=='__main__':unittest.main()
