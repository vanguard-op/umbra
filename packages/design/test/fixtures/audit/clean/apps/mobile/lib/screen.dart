import 'package:flutter/material.dart';

class Screen extends StatelessWidget {
  const Screen({super.key});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.all(Theme.of(context).extension<Object>() == null ? 0 : 0),
      child: const Text('Ready', style: Theme.of(context).textTheme.bodyMedium),
    );
  }
}
