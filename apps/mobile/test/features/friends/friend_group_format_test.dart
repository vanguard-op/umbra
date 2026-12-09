import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/friends/data/friend_group_format.dart';

void main() {
  test('a name at the 60-character bound is valid', () {
    final check = checkGroupName('x' * friendGroupNameMaxLength);

    expect(check.isValid, isTrue);
  });

  test('a name longer than 60 characters is rejected', () {
    final check = checkGroupName('x' * (friendGroupNameMaxLength + 1));

    expect(check.problem, GroupNameProblem.tooLong);
  });

  test('an empty or whitespace-only name is rejected', () {
    expect(checkGroupName('').problem, GroupNameProblem.empty);
    expect(checkGroupName('   ').problem, GroupNameProblem.empty);
  });

  test('a duplicate ignores case and surrounding whitespace', () {
    final check = checkGroupName(
      '  close FRIENDS ',
      takenNames: ['Close friends', 'Family'],
    );

    expect(check.problem, GroupNameProblem.duplicate);
    expect(check.duplicateName, 'Close friends');
  });

  test('the group being renamed does not collide with itself', () {
    final check = checkGroupName('Close friends', takenNames: const []);

    expect(check.isValid, isTrue);
  });
}
