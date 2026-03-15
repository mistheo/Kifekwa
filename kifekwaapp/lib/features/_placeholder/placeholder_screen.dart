import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// A generic placeholder screen used for routes whose actual screens
/// are not yet implemented.
///
/// This provides a consistent UI with the neo-brutalism style while
/// screens are being developed.
class PlaceholderScreen extends StatelessWidget {
  /// The title displayed on the screen.
  final String title;

  /// An optional subtitle displayed below the title.
  final String? subtitle;

  /// An optional icon displayed above the title.
  final IconData? icon;

  /// The background color of the screen.
  final Color backgroundColor;

  /// Whether to show a back button in the app bar.
  final bool showBackButton;

  const PlaceholderScreen({
    super.key,
    required this.title,
    this.subtitle,
    this.icon,
    this.backgroundColor = const Color(0xFFFFF8E7), // cream
    this.showBackButton = false,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: backgroundColor,
      appBar: showBackButton
          ? AppBar(
              backgroundColor: backgroundColor,
              elevation: 0,
              leading: IconButton(
                icon: const Icon(Icons.arrow_back, color: Color(0xFF1A1A2E)),
                onPressed: () => Navigator.of(context).pop(),
              ),
            )
          : null,
      body: Center(
        child: Container(
          margin: const EdgeInsets.all(24),
          padding: const EdgeInsets.all(24),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: const Color(0xFF1A1A2E),
              width: 2.5,
            ),
            boxShadow: const [
              BoxShadow(
                color: Color(0xFF1A1A2E),
                offset: Offset(4, 4),
              ),
            ],
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (icon != null) ...[
                Container(
                  width: 64,
                  height: 64,
                  decoration: BoxDecoration(
                    color: const Color(0xFFA8D8EA), // skyBlue
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(
                      color: const Color(0xFF1A1A2E),
                      width: 2,
                    ),
                  ),
                  child: Icon(
                    icon,
                    size: 32,
                    color: const Color(0xFF1A1A2E),
                  ),
                ),
                const SizedBox(height: 16),
              ],
              Text(
                title,
                style: GoogleFonts.syne(
                  fontSize: 24,
                  fontWeight: FontWeight.w800,
                  color: const Color(0xFF1A1A2E),
                ),
                textAlign: TextAlign.center,
              ),
              if (subtitle != null) ...[
                const SizedBox(height: 8),
                Text(
                  subtitle!,
                  style: GoogleFonts.spaceMono(
                    fontSize: 14,
                    color: const Color(0xFF1A1A2E).withValues(alpha: 0.7),
                  ),
                  textAlign: TextAlign.center,
                ),
              ],
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: const Color(0xFFFFE5A0), // warning/lemon
                  borderRadius: BorderRadius.circular(4),
                  border: Border.all(
                    color: const Color(0xFF1A1A2E),
                    width: 1.5,
                  ),
                ),
                child: Text(
                  'En construction',
                  style: GoogleFonts.spaceMono(
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                    color: const Color(0xFF1A1A2E),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
