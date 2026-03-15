/// Helper pour determiner les jours feries francais.
///
/// Inclut les jours feries fixes et mobiles (Paques, Ascension, Pentecote).
class FrenchHolidays {
  FrenchHolidays._();

  /// Verifie si une date est un jour ferie francais
  static bool isHoliday(DateTime date) {
    final dominated = DateTime(date.year, date.month, date.day);
    return getHolidaysForYear(date.year).contains(dominated);
  }

  /// Retourne tous les jours feries pour une annee donnee
  static Set<DateTime> getHolidaysForYear(int year) {
    final holidays = <DateTime>{
      // Jours feries fixes
      DateTime(year, 1, 1), // Jour de l'an
      DateTime(year, 5, 1), // Fete du travail
      DateTime(year, 5, 8), // Victoire 1945
      DateTime(year, 7, 14), // Fete nationale
      DateTime(year, 8, 15), // Assomption
      DateTime(year, 11, 1), // Toussaint
      DateTime(year, 11, 11), // Armistice
      DateTime(year, 12, 25), // Noel
    };

    // Jours feries mobiles bases sur Paques
    final easter = _calculateEaster(year);
    holidays.addAll([
      easter.add(const Duration(days: 1)), // Lundi de Paques
      easter.add(const Duration(days: 39)), // Ascension
      easter.add(const Duration(days: 50)), // Lundi de Pentecote
    ]);

    return holidays;
  }

  /// Calcule la date de Paques pour une annee donnee
  /// Utilise l'algorithme de Meeus/Jones/Butcher
  static DateTime _calculateEaster(int year) {
    final a = year % 19;
    final b = year ~/ 100;
    final c = year % 100;
    final d = b ~/ 4;
    final e = b % 4;
    final f = (b + 8) ~/ 25;
    final g = (b - f + 1) ~/ 3;
    final h = (19 * a + b - d - g + 15) % 30;
    final i = c ~/ 4;
    final k = c % 4;
    final l = (32 + 2 * e + 2 * i - h - k) % 7;
    final m = (a + 11 * h + 22 * l) ~/ 451;
    final month = (h + l - 7 * m + 114) ~/ 31;
    final day = ((h + l - 7 * m + 114) % 31) + 1;

    return DateTime(year, month, day);
  }
}
