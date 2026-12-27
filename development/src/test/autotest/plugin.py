"""Classic Body Pouches test fixtures only. BP2 and the VRIF runtime use other protocols."""
PLUGIN = {'id': 'body', 'requires': ['vrik'], 'modules': ['subject_state', 'potion_fixture']}

from . import subject_state, potion_fixture

SELECTORS = {'observation': (subject_state, potion_fixture)}
BOUNDARY_READS = subject_state.READS
configure_subject = subject_state.configure


def profile_outputs(configuration):
    return {item['handednessProfileIni'] for item in configuration.get('subject_state_bindings', {}).values()
            if 'handednessProfileIni' in item}
