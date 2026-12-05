import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/app.dart';

void main() {
  testWidgets('home route renders the product intro', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: UmbraApp()));
    await tester.pumpAndSettle();

    expect(find.text('Umbra'), findsOneWidget);
    expect(find.text('Your shadow, in the room.'), findsOneWidget);
  });
}
