import 'package:flutter/material.dart';

class Screen extends StatelessWidget {
  const Screen({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(
        color: Color(0xFFF5F3F1),
        borderRadius: BorderRadius.all(Radius.circular(12)),
        boxShadow: <BoxShadow>[BoxShadow(color: Color(0x33000000), blurRadius: 4)],
      ),
      padding: const EdgeInsets.all(16),
      child: const SizedBox(
        height: 48,
        child: Text('Raw', style: TextStyle(fontSize: 15)),
      ),
    );
  }
}
