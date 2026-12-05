import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/policy/data/policy_format.dart';
import 'package:umbra/features/policy/data/policy_models.dart';

import 'support/policy_fakes.dart';

void main() {
  group('quiet hours', () {
    test('classifies the four declared states', () {
      expect(classifyQuietWindow('', '').state, QuietState.notSet);
      expect(classifyQuietWindow('22:00', '22:00').state, QuietState.equal);
      expect(classifyQuietWindow('22:00', '07:00').state, QuietState.overnight);
      expect(classifyQuietWindow('22:00', '07:00').window, '22:00–07:00');
      expect(classifyQuietWindow('09:00', '17:00').state, QuietState.daytime);
    });

    test('treats a single field or a malformed time as invalid', () {
      expect(classifyQuietWindow('22:00', '').state, QuietState.invalid);
      expect(classifyQuietWindow('', '07:00').state, QuietState.invalid);
      expect(classifyQuietWindow('25:00', '07:00').state, QuietState.invalid);
      expect(classifyQuietWindow('7:00', '07:00').state, QuietState.invalid);
    });

    test('a saved rule summary drops an equal or absent window', () {
      expect(
        ruleQuietWindow(
          policyRule('a', quietStart: '22:00', quietEnd: '07:00'),
        ),
        '22:00–07:00',
      );
      expect(
        ruleQuietWindow(
          policyRule('b', quietStart: '09:00', quietEnd: '09:00'),
        ),
        isNull,
      );
      expect(ruleQuietWindow(policyRule('c')), isNull);
    });
  });

  group('defaults and precedence', () {
    test(
      'reads the account-wide rule and falls back to the FEAT-005 default',
      () {
        final rules = [
          policyRule(
            'global-messaging',
            actionCategory: 'messaging',
            decision: 'block',
          ),
        ];

        expect(defaultDecisionFor(rules, 'messaging'), 'block');
        expect(defaultDecisionFor(rules, 'purchases'), 'ask');
        expect(defaultDecisionFor(rules, 'data_sharing'), 'block');
      },
    );

    test('finds a narrower rule for the same action category only', () {
      final broader = policyRule(
        'global',
        scopeType: 'global',
        actionCategory: 'scheduling',
      );
      final narrower = policyRule(
        'friend',
        scopeType: 'relationship',
        scopeId: 'friendship-1',
        actionCategory: 'scheduling',
      );
      final otherCategory = policyRule(
        'friend-shopping',
        scopeType: 'relationship',
        scopeId: 'friendship-1',
        actionCategory: 'purchases',
      );

      expect(
        moreSpecificRule(
          [broader, narrower, otherCategory],
          currentId: broader.id,
          scopeType: broader.scopeType,
          actionCategory: broader.actionCategory,
        ),
        narrower,
      );
      expect(
        moreSpecificRule(
          [narrower],
          currentId: narrower.id,
          scopeType: narrower.scopeType,
          actionCategory: narrower.actionCategory,
        ),
        isNull,
      );
    });
  });

  test('formats cents as the amount the owner typed', () {
    expect(formatSpend(5000, 'en-US'), r'$50.00');
    expect(formatSpend(0, 'en-US'), r'$0.00');
  });

  group('PolicyRuleDraft', () {
    test(
      'a create body omits absent spend, quiet hours, and a broad scope id',
      () {
        const draft = PolicyRuleDraft(
          scopeType: 'global',
          actionCategory: 'scheduling',
          decision: 'allow',
        );

        expect(draft.toCreateJson(), {
          'scopeType': 'global',
          'actionCategory': 'scheduling',
          'decision': 'allow',
        });
      },
    );

    test(
      'a create body carries a scoped identifier, spend, and quiet pair',
      () {
        const draft = PolicyRuleDraft(
          scopeType: 'group',
          scopeId: 'group-1',
          actionCategory: 'purchases',
          decision: 'ask',
          spendLimitCents: 5000,
          quietStart: '22:00',
          quietEnd: '07:00',
        );

        expect(draft.toCreateJson(), {
          'scopeType': 'group',
          'scopeId': 'group-1',
          'actionCategory': 'purchases',
          'decision': 'ask',
          'spendLimitCents': 5000,
          'quietStart': '22:00',
          'quietEnd': '07:00',
        });
      },
    );

    test(
      'an update clears a saved limit and a saved window with the equal pair',
      () {
        const draft = PolicyRuleDraft(
          ruleId: 'rule-1',
          scopeType: 'global',
          actionCategory: 'purchases',
          decision: 'allow',
          clearSpendLimit: true,
          clearQuietWindow: true,
        );

        final body = draft.toUpdateJson();

        expect(body['spendLimitCents'], isNull);
        expect(body['quietStart'], '00:00');
        expect(body['quietEnd'], '00:00');
      },
    );

    test('an update omits an already-empty limit and window', () {
      const draft = PolicyRuleDraft(
        ruleId: 'rule-1',
        scopeType: 'global',
        actionCategory: 'purchases',
        decision: 'allow',
      );

      final body = draft.toUpdateJson();

      expect(body.containsKey('spendLimitCents'), isFalse);
      expect(body.containsKey('quietStart'), isFalse);
    });
  });
}
