"""The validator's reading of the project's live channels (doc 16 §2.20, doc 24 §3.4, doc 32 §3.17):
`service.socket.send` in rules and `ctx.socket` in a component's scripts. Every case below is one the platform refuses
only when the rule first runs, or the page script first listens.

Run:  python3 -m unittest discover -s tools/tests -v
"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from mrjunkit import validate_cmds  # noqa: E402


class Recorder:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, message):
        self.errors.append(message)

    def warn(self, message):
        self.warnings.append(message)


class _Project:
    def __init__(self, rules=()):
        self.root = "/nonexistent-bundle"
        self.rep = {"rules": [{"name": name, "ruleType": rule_type, "rule": {"ruleScriptStr": script}}
                              for name, rule_type, script in rules]}
        self.cruds_file = None


def socket_check(*rules):
    r = Recorder()
    validate_cmds._check_rule_uses_socket(_Project(rules=rules), r)
    return r


def rule(script, rule_type="EXECUTION_RULE", name="Order saved"):
    return name, rule_type, script


class RulesUseTheSocket(unittest.TestCase):

    def test_the_documented_calls_are_silent(self):
        r = socket_check(rule("""
            service.socket.send('orders.changed', [id: order.id], [roleGroups: ['Sales']])
            service.socket.send('chat.room-7', [text: 'hi'], [users: ['ann@acme.com'], keys: ['ERP sync']])
            service.socket.send('board.refresh', null, [everyone: true])
            service.socket.send(channel: 'orders.changed', data: [id: 7], to: [users: [o.owner]])
            service.socket.send("jobs.${kind}", data, to)   // built at run time: left alone
        """))
        self.assertEqual([], r.errors)

    def test_a_predicate_and_a_validation_rule_are_refused_and_so_is_one_that_calls_a_sender(self):
        r = socket_check(
            rule("service.socket.send('a.b', null, [everyone: true]); return true", "PREDICATE", "May see"),
            rule("service.socket.send('a.b', null, [everyone: true])", "VALIDATION_RULE", "Check"),
            rule("return service.rule('Announce')", "PREDICATE", "Calls it"),
            rule("service.socket.send('a.b', null, [everyone: true])", "EXECUTION_RULE", "Announce"))
        self.assertEqual(3, len(r.errors), r.errors)
        self.assertIn("rule 'May see' is a PREDICATE and uses service.socket", r.errors[0])
        self.assertIn("rule 'Check' is a VALIDATION_RULE", r.errors[1])
        self.assertIn("calls rule 'Announce', which uses service.socket", r.errors[2])

    def test_a_member_that_does_not_exist_is_an_error(self):
        r = socket_check(rule("service.socket.broadcast('a.b', [x: 1])\nservice.socket.on('a.b')"))
        self.assertEqual(2, len(r.errors), r.errors)
        self.assertIn("service.socket.broadcast, which does not exist", r.errors[0])

    def test_a_channel_the_runtime_refuses_is_an_error(self):
        for name in ("Orders.Changed", "a", "orders..changed", "dokie.notifications"):
            r = socket_check(rule("service.socket.send('%s', null, [everyone: true])" % name))
            self.assertEqual(1, len(r.errors), (name, r.errors))
        r = socket_check(rule("service.socket.send(channel: 'Bad Name', data: 1, to: [everyone: true])"))
        self.assertEqual(1, len(r.errors), r.errors)

    def test_a_key_the_call_or_its_recipients_do_not_take_is_an_error(self):
        r = socket_check(rule("service.socket.send(channel: 'a.b', payload: 1, to: [everyone: true])"))
        self.assertTrue(any("'payload:'" in e for e in r.errors), r.errors)
        r = socket_check(rule("service.socket.send('a.b', 1, [roleGroup: ['Sales']])"))
        self.assertTrue(any("roleGroup" in e and "no kind of recipient" in e for e in r.errors), r.errors)


class PageScriptsUseTheSocket(unittest.TestCase):

    @staticmethod
    def check(code):
        r = Recorder()
        validate_cmds._check_studio_socket({"scripts": [{"name": "main", "code": code}]}, {"name": "Board"}, r)
        return r

    def test_the_documented_calls_are_silent(self):
        r = self.check("""
            const off = ctx.socket.on('orders.changed', (data, message) => reload(data.id));
            await ctx.socket.send('chat.room-7', {text}, {users: [peer]});
            if (ctx.socket.available && ctx.socket.state === 'open') { ctx.socket.off('orders.changed', fn); }
            ctx.socket.on(`room.${id}`, fn);
        """)
        self.assertEqual([], r.errors)

    def test_a_member_or_a_channel_the_runtime_refuses_is_an_error(self):
        r = self.check("ctx.socket.subscribe('a.b'); ctx.socket.on('Orders', fn); ctx.socket.send('dokie.x', 1)")
        self.assertEqual(3, len(r.errors), r.errors)
        self.assertIn("ctx.socket.subscribe, which does not exist", r.errors[0])


class PackagesCarryTheirListenerRules(unittest.TestCase):

    def test_a_channels_listener_rule_the_file_lacks_is_said(self):
        from mrjunkit import core
        rep = {"rules": [{"identifier": "rule-here"}],
               "apiExposures": [{"kind": "SOCKET", "slug": "orders-live", "channels": [
                   {"name": "orders.place", "ruleIdentifier": "rule-gone"},
                   {"name": "orders.check", "ruleIdentifier": "rule-here"},
                   {"name": "orders.changed"}]}]}
        self.assertEqual([("orders-live", "orders.place", "rule-gone")], core.api_exposure_missing_listener_rules(rep))
        self.assertEqual([], core.api_exposure_missing_listener_rules({"rules": []}))


if __name__ == "__main__":
    unittest.main()
