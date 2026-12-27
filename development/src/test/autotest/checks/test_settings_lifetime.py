import unittest
from skyrim_autotest import subject_state
from test_extension_plan_lifetime import (ExtensionPlanLifetimeTests as _Base, SAVE_LABEL, platform_step,
                                          spawn, plain_saves, read_actor)


def subject_settings_restart():
    return platform_step('object.perform', {
        'action': subject_state.ACTION, 'subject': 'test-module', 'saveTag': SAVE_LABEL,
        'scope': 'owned-disposable-profile', 'settings': {'language': 'en', 'logLevel': 'info', 'mayEnableSlots': True},
        'inputHandedness': 'right', 'bodySlotFixtures': [], 'restoration': subject_state.RESTORATION,
    })


class SettingsLifetime(unittest.TestCase):
    setUp = _Base.setUp
    prepare = _Base.prepare

    def test_restart_invalidates_prior_actor(self):
        with self.assertRaisesRegex(ValueError, 'TestNpc is from a previous world'):
            self.prepare(spawn('TestNpc'), plain_saves('save_game'), subject_settings_restart(), read_actor('TestNpc'))


del _Base
