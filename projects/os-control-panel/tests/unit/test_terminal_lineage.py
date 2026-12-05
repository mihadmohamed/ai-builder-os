from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from control_plane.terminal_lineage import diagnosis_route


class TerminalLineageTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((Path(__file__).parents[1] / 'fixtures/r136/r116-terminal-lineage.json').read_text())

    def project(self, fixture=None):
        data = deepcopy(fixture or self.fixture)
        request = SimpleNamespace(**data.pop('request'))
        return diagnosis_route(request, **data)

    def test_exact_r116_r126_regression_preserves_sources(self):
        before = deepcopy(self.fixture)
        result = self.project()
        self.assertEqual(result.outcome, 'satisfied')
        self.assertIn('experiment-r116-taskplan-target-aware-v1', result.evidence)
        self.assertEqual(self.fixture, before)
        self.assertEqual(self.project(), result)

    def test_each_terminal_experiment_outcome_consumes_review_without_adoption_claim(self):
        for state in ['adopted', 'rejected', 'inconclusive', 'rolled_back']:
            with self.subTest(state=state):
                self.fixture['experiments'][0]['status'] = state
                self.assertEqual(self.project().outcome, 'satisfied')

    def test_partial_experiment_conflicts_with_terminal_signal(self):
        for state in ['planned', 'running', 'unknown']:
            self.fixture['experiments'][0]['status'] = state
            self.assertEqual(self.project().outcome, 'ambiguous')

    def test_unresolved_signal_stays_actionable_even_with_terminal_experiment(self):
        for state in ['open', 'diagnosing', 'experimenting']:
            self.fixture['signals'][0]['status'] = state
            self.assertEqual(self.project().outcome, 'actionable')

    def test_terminal_signal_without_experiment_is_consumed_not_delivery(self):
        self.fixture['experiments'] = []
        self.assertEqual(self.project().outcome, 'consumed')

    def test_dismissed_signal_supersedes_review(self):
        self.fixture['signals'][0]['status'] = 'dismissed'
        self.assertEqual(self.project().outcome, 'superseded')

    def test_missing_and_duplicate_identities_fail_closed(self):
        for key in ['signals', 'diagnoses']:
            for values in [[], self.fixture[key] * 2]:
                data = deepcopy(self.fixture)
                data[key] = values
                self.assertEqual(self.project(data).outcome, 'ambiguous')
        data = deepcopy(self.fixture)
        data['experiments'] *= 2
        self.assertEqual(self.project(data).outcome, 'ambiguous')

    def test_mismatched_links_and_capabilities_fail_closed(self):
        for key, field in [('diagnoses', 'signal_id'), ('signals', 'capability_id'),
                           ('signals', 'project'), ('experiments', 'signal_id')]:
            data = deepcopy(self.fixture)
            data[key][0][field] = 'wrong-identity'
            self.assertEqual(self.project(data).outcome, 'ambiguous')

    def test_stale_diagnosis_pointer_and_unknown_state_fail_closed(self):
        self.fixture['request']['diagnosis_id'] = 'missing'
        self.assertEqual(self.project().outcome, 'ambiguous')

    def test_prose_and_timestamps_cannot_supply_missing_links(self):
        self.fixture['diagnoses'] = []
        self.fixture['signals'][0]['summary'] = 'Everything is DONE including R116 and R126'
        self.fixture['signals'][0]['resolved_at'] = '2099-01-01'
        self.assertEqual(self.project().outcome, 'ambiguous')


if __name__ == '__main__':
    unittest.main()
