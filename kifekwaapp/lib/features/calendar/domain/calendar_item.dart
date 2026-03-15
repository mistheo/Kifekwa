import 'dart:ui';

/// Classe abstraite representant un element du calendrier (event ou period).
///
/// Utilisee pour melanger events et periods dans une liste chronologique.
abstract class CalendarItem {
  /// Date utilisee pour le tri chronologique
  DateTime get sortDate;

  /// Indique si c'est un evenement (true) ou une periode (false)
  bool get isEvent;
}

/// Represente un evenement dans le calendrier.
class EventItem extends CalendarItem {
  EventItem({
    required this.id,
    required this.title,
    required this.startDateTime,
    required this.endDateTime,
    required this.color,
    this.location,
    this.isRecurring = false,
    this.isAllDay = false,
  });

  /// Identifiant unique de l'evenement
  final String id;

  /// Titre de l'evenement
  final String title;

  /// Date et heure de debut
  final DateTime startDateTime;

  /// Date et heure de fin
  final DateTime endDateTime;

  /// Couleur de l'evenement (pastel)
  final Color color;

  /// Lieu optionnel
  final String? location;

  /// Indique si l'evenement est recurrent
  final bool isRecurring;

  /// Indique si l'evenement dure toute la journee
  final bool isAllDay;

  @override
  DateTime get sortDate => startDateTime;

  @override
  bool get isEvent => true;
}

/// Categorie de periode (conforme au CDC).
enum PeriodCategory {
  schoolHolidays,
  publicHolidays,
  workSprint,
  exams,
  travel,
  custom,
}

/// Represente une periode dans le calendrier.
class PeriodItem extends CalendarItem {
  PeriodItem({
    required this.id,
    required this.title,
    required this.startDate,
    required this.endDate,
    required this.color,
    this.category = PeriodCategory.custom,
    this.description,
  });

  /// Identifiant unique de la periode
  final String id;

  /// Titre de la periode
  final String title;

  /// Date de debut (jour entier, pas d'heure)
  final DateTime startDate;

  /// Date de fin (incluse)
  final DateTime endDate;

  /// Couleur de la periode (pastel)
  final Color color;

  /// Categorie de la periode
  final PeriodCategory category;

  /// Description optionnelle
  final String? description;

  @override
  DateTime get sortDate => startDate;

  @override
  bool get isEvent => false;
}
