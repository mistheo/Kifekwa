import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/neo_button.dart';
import '../../../core/widgets/neo_card.dart';
import '../../../core/widgets/neo_input.dart';
import '../../../router/route_paths.dart';
import '../data/auth_repository_provider.dart';

/// Ecran de recuperation de compte de l'application Kifekwa.
///
/// Permet a un utilisateur de reinitialiser son mot de passe
/// en utilisant son code de recuperation. Apres la reinitialisation,
/// un nouveau code de recuperation est genere et affiche.
class RecoveryScreen extends ConsumerStatefulWidget {
  const RecoveryScreen({super.key});

  @override
  ConsumerState<RecoveryScreen> createState() => _RecoveryScreenState();
}

class _RecoveryScreenState extends ConsumerState<RecoveryScreen> {
  final _usernameController = TextEditingController();
  final _recoveryCodeController = TextEditingController();
  final _newPasswordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();

  final _usernameFocusNode = FocusNode();
  final _recoveryCodeFocusNode = FocusNode();
  final _newPasswordFocusNode = FocusNode();
  final _confirmPasswordFocusNode = FocusNode();

  bool _isLoading = false;
  bool _obscurePassword = true;
  bool _obscureConfirmPassword = true;
  String? _errorMessage;

  // Etat de l'ecran : step 1 (formulaire) ou step 2 (nouveau code de recuperation)
  int _currentStep = 1;
  String? _newRecoveryCode;

  @override
  void dispose() {
    _usernameController.dispose();
    _recoveryCodeController.dispose();
    _newPasswordController.dispose();
    _confirmPasswordController.dispose();
    _usernameFocusNode.dispose();
    _recoveryCodeFocusNode.dispose();
    _newPasswordFocusNode.dispose();
    _confirmPasswordFocusNode.dispose();
    super.dispose();
  }

  /// Valide les champs du formulaire.
  String? _validateForm() {
    final username = _usernameController.text.trim();
    final recoveryCode = _recoveryCodeController.text.trim();
    final newPassword = _newPasswordController.text;
    final confirmPassword = _confirmPasswordController.text;

    if (username.isEmpty) {
      return 'Veuillez entrer votre pseudo';
    }
    if (username.length < 3) {
      return 'Le pseudo doit contenir au moins 3 caracteres';
    }
    if (recoveryCode.isEmpty) {
      return 'Veuillez entrer votre code de recuperation';
    }
    // Allow both formats: XXXX-XXXX or XXXXXXXX
    final cleanCode = recoveryCode.replaceAll('-', '');
    if (cleanCode.length != 8) {
      return 'Le code de recuperation doit contenir 8 caracteres';
    }
    if (newPassword.isEmpty) {
      return 'Veuillez entrer un nouveau mot de passe';
    }
    if (newPassword.length < 8) {
      return 'Le mot de passe doit contenir au moins 8 caracteres';
    }
    if (confirmPassword != newPassword) {
      return 'Les mots de passe ne correspondent pas';
    }

    return null;
  }

  /// Gere la soumission du formulaire de recuperation.
  Future<void> _handleRecover() async {
    // Validation locale
    final validationError = _validateForm();
    if (validationError != null) {
      setState(() {
        _errorMessage = validationError;
      });
      return;
    }

    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final authRepository = ref.read(authRepositoryProvider);
      final newCode = await authRepository.recover(
        username: _usernameController.text.trim(),
        recoveryCode: _recoveryCodeController.text.trim(),
        newPassword: _newPasswordController.text,
      );

      // Passer a l'etape 2 avec le nouveau code de recuperation
      setState(() {
        _newRecoveryCode = newCode;
        _currentStep = 2;
      });
    } on DioException catch (e) {
      String errorMessage = 'Une erreur est survenue';

      if (e.response != null) {
        final statusCode = e.response!.statusCode;
        final data = e.response!.data;

        if (statusCode == 400 || statusCode == 401) {
          errorMessage = 'Code de recuperation invalide';
        } else if (statusCode == 404) {
          errorMessage = 'Utilisateur non trouve';
        } else if (statusCode == 422) {
          // Erreur de validation
          if (data is Map && data.containsKey('detail')) {
            final detail = data['detail'];
            if (detail is List && detail.isNotEmpty) {
              errorMessage = detail.first['msg'] ?? errorMessage;
            } else if (detail is String) {
              errorMessage = detail;
            }
          }
        } else if (statusCode == 429) {
          errorMessage = 'Trop de tentatives. Reessayez dans quelques minutes.';
        } else if (data is Map) {
          errorMessage = data['detail'] ?? data['message'] ?? errorMessage;
        }
      } else if (e.type == DioExceptionType.connectionTimeout ||
          e.type == DioExceptionType.receiveTimeout) {
        errorMessage =
            'Connexion au serveur impossible. Verifiez votre connexion.';
      } else if (e.type == DioExceptionType.connectionError) {
        errorMessage = 'Impossible de joindre le serveur.';
      }

      setState(() {
        _errorMessage = errorMessage;
      });
    } catch (e) {
      setState(() {
        _errorMessage = 'Une erreur inattendue est survenue';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  /// Copie le nouveau code de recuperation dans le presse-papier.
  Future<void> _copyRecoveryCode() async {
    if (_newRecoveryCode != null) {
      await Clipboard.setData(
        ClipboardData(text: _newRecoveryCode!),
      );
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              'Code copie dans le presse-papier',
              style: GoogleFonts.spaceMono(
                fontSize: 14,
                color: AppColors.border,
              ),
            ),
            backgroundColor: AppColors.mint,
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(
              borderRadius: NeoBrutalTheme.radiusMedium,
              side: const BorderSide(
                color: AppColors.border,
                width: NeoBrutalTheme.borderWidth,
              ),
            ),
          ),
        );
      }
    }
  }

  /// Confirme que l'utilisateur a note le code et retourne au login.
  void _handleCodeConfirmed() {
    context.go(RoutePaths.login);
  }

  /// Gere le bouton retour.
  void _handleBack() {
    context.go(RoutePaths.login);
  }

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, result) {
        if (!didPop) {
          _handleBack();
        }
      },
      child: Scaffold(
        backgroundColor: AppColors.cream,
        body: SafeArea(
          child: _currentStep == 1 ? _buildStep1() : _buildStep2(),
        ),
      ),
    );
  }

  /// Construit l'etape 1 : formulaire de recuperation.
  Widget _buildStep1() {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingXL,
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Bouton retour
            Align(
              alignment: Alignment.centerLeft,
              child: GestureDetector(
                onTap: _handleBack,
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(
                      Icons.arrow_back,
                      color: AppColors.border,
                      size: 20,
                    ),
                    const SizedBox(width: NeoBrutalTheme.paddingS),
                    Text(
                      'Retour',
                      style: GoogleFonts.spaceMono(
                        fontSize: 14,
                        fontWeight: FontWeight.w500,
                        color: AppColors.border,
                      ),
                    ),
                  ],
                ),
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Logo K? compact (64x64) en peach
            SizedBox(
              width: 64,
              height: 64,
              child: NeoCard(
                color: AppColors.peach,
                style: NeoCardStyle.elevated,
                borderWidth: NeoBrutalTheme.borderWidthThick,
                padding: EdgeInsets.zero,
                child: Center(
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    child: Text(
                      'K?',
                      maxLines: 1,
                      style: GoogleFonts.syne(
                        fontSize: 28,
                        fontWeight: FontWeight.w800,
                        color: AppColors.border,
                      ),
                    ),
                  ),
                ),
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Titre "Recuperation"
            Text(
              'Recuperation',
              style: GoogleFonts.syne(
                fontSize: 26,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingS),

            // Sous-titre
            Text(
              'Entrez votre code de recuperation',
              style: GoogleFonts.spaceMono(
                fontSize: 14,
                fontWeight: FontWeight.w400,
                color: AppColors.border.withValues(alpha: 0.7),
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXXL),

            // Message d'erreur
            if (_errorMessage != null) ...[
              NeoCard(
                color: AppColors.coral,
                padding: const EdgeInsets.all(NeoBrutalTheme.paddingM),
                child: Row(
                  children: [
                    const Icon(
                      Icons.error_outline,
                      color: AppColors.border,
                      size: 20,
                    ),
                    const SizedBox(width: NeoBrutalTheme.paddingS),
                    Expanded(
                      child: Text(
                        _errorMessage!,
                        style: GoogleFonts.spaceMono(
                          fontSize: 13,
                          fontWeight: FontWeight.w400,
                          color: AppColors.border,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: NeoBrutalTheme.paddingL),
            ],

            // Champ Pseudo
            NeoInput(
              label: 'Pseudo',
              controller: _usernameController,
              focusNode: _usernameFocusNode,
              prefixIcon: Icons.person_outline,
              hintText: 'Entrez votre pseudo',
              enabled: !_isLoading,
              textInputAction: TextInputAction.next,
              onSubmitted: (_) {
                _recoveryCodeFocusNode.requestFocus();
              },
            ),

            const SizedBox(height: NeoBrutalTheme.paddingL),

            // Champ Code de recuperation
            NeoInput(
              label: 'Code de recuperation',
              controller: _recoveryCodeController,
              focusNode: _recoveryCodeFocusNode,
              prefixIcon: Icons.key,
              hintText: 'XXXX-XXXX',
              enabled: !_isLoading,
              textInputAction: TextInputAction.next,
              onSubmitted: (_) {
                _newPasswordFocusNode.requestFocus();
              },
            ),

            const SizedBox(height: NeoBrutalTheme.paddingL),

            // Champ Nouveau mot de passe
            NeoInput(
              label: 'Nouveau mot de passe',
              controller: _newPasswordController,
              focusNode: _newPasswordFocusNode,
              prefixIcon: Icons.lock_outline,
              hintText: 'Minimum 8 caracteres',
              obscureText: _obscurePassword,
              enabled: !_isLoading,
              textInputAction: TextInputAction.next,
              suffixIcon: _obscurePassword
                  ? Icons.visibility_outlined
                  : Icons.visibility_off_outlined,
              onSuffixTap: () {
                setState(() {
                  _obscurePassword = !_obscurePassword;
                });
              },
              onSubmitted: (_) {
                _confirmPasswordFocusNode.requestFocus();
              },
            ),

            const SizedBox(height: NeoBrutalTheme.paddingL),

            // Champ Confirmation mot de passe
            NeoInput(
              label: 'Confirmer le mot de passe',
              controller: _confirmPasswordController,
              focusNode: _confirmPasswordFocusNode,
              prefixIcon: Icons.lock_outline,
              hintText: 'Repetez votre mot de passe',
              obscureText: _obscureConfirmPassword,
              enabled: !_isLoading,
              textInputAction: TextInputAction.done,
              suffixIcon: _obscureConfirmPassword
                  ? Icons.visibility_outlined
                  : Icons.visibility_off_outlined,
              onSuffixTap: () {
                setState(() {
                  _obscureConfirmPassword = !_obscureConfirmPassword;
                });
              },
              onSubmitted: (_) {
                _handleRecover();
              },
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Bouton "Reinitialiser"
            NeoButton(
              label: _isLoading ? 'Reinitialisation...' : 'Reinitialiser',
              color: AppColors.peach,
              fullWidth: true,
              enabled: !_isLoading,
              onPressed: _isLoading ? null : _handleRecover,
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Lien vers connexion
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(
                  'Vous vous souvenez?',
                  style: GoogleFonts.spaceMono(
                    fontSize: 13,
                    color: AppColors.border.withValues(alpha: 0.7),
                  ),
                ),
                TextButton(
                  onPressed:
                      _isLoading ? null : () => context.go(RoutePaths.login),
                  child: Text(
                    'Connectez-vous',
                    style: GoogleFonts.spaceMono(
                      fontSize: 13,
                      fontWeight: FontWeight.w700,
                      color: AppColors.hotPink,
                      decoration: TextDecoration.underline,
                      decorationColor: AppColors.hotPink,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  /// Construit l'etape 2 : affichage du nouveau code de recuperation.
  Widget _buildStep2() {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingXL,
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Icone de succes
            SizedBox(
              width: 72,
              height: 72,
              child: NeoCard(
                color: AppColors.success,
                style: NeoCardStyle.elevated,
                borderWidth: NeoBrutalTheme.borderWidthThick,
                padding: EdgeInsets.zero,
                child: const Center(
                  child: Icon(
                    Icons.check,
                    color: AppColors.border,
                    size: 36,
                  ),
                ),
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Titre
            Text(
              'Mot de passe reinitialise !',
              style: GoogleFonts.syne(
                fontSize: 26,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
              textAlign: TextAlign.center,
            ),

            const SizedBox(height: NeoBrutalTheme.paddingS),

            // Sous-titre
            Text(
              'Vous pouvez maintenant vous connecter',
              style: GoogleFonts.spaceMono(
                fontSize: 14,
                fontWeight: FontWeight.w400,
                color: AppColors.border.withValues(alpha: 0.7),
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXXL),

            // NeoCard Warning avec le nouveau code de recuperation
            NeoCard(
              color: AppColors.warning,
              style: NeoCardStyle.elevated,
              padding: const EdgeInsets.all(NeoBrutalTheme.paddingXL),
              child: Column(
                children: [
                  // Icone d'avertissement
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const Icon(
                        Icons.warning_amber_rounded,
                        color: AppColors.border,
                        size: 24,
                      ),
                      const SizedBox(width: NeoBrutalTheme.paddingS),
                      Text(
                        'NOUVEAU CODE',
                        style: GoogleFonts.syne(
                          fontSize: 14,
                          fontWeight: FontWeight.w700,
                          color: AppColors.border,
                          letterSpacing: 1.2,
                        ),
                      ),
                    ],
                  ),

                  const SizedBox(height: NeoBrutalTheme.paddingL),

                  // Nouveau code de recuperation en gros
                  GestureDetector(
                    onTap: _copyRecoveryCode,
                    child: NeoCard(
                      color: AppColors.white,
                      style: NeoCardStyle.standard,
                      padding: const EdgeInsets.symmetric(
                        horizontal: NeoBrutalTheme.paddingXL,
                        vertical: NeoBrutalTheme.paddingL,
                      ),
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            _newRecoveryCode ?? '----',
                            style: GoogleFonts.spaceMono(
                              fontSize: 28,
                              fontWeight: FontWeight.w700,
                              color: AppColors.border,
                              letterSpacing: 2,
                            ),
                          ),
                          const SizedBox(width: NeoBrutalTheme.paddingM),
                          const Icon(
                            Icons.copy,
                            color: AppColors.border,
                            size: 20,
                          ),
                        ],
                      ),
                    ),
                  ),

                  const SizedBox(height: NeoBrutalTheme.paddingL),

                  // Message d'avertissement
                  Text(
                    'Votre ancien code n\'est plus valide.\n'
                    'Notez ce nouveau code precieusement,\n'
                    'il vous permettra de recuperer\n'
                    'votre compte a l\'avenir.',
                    textAlign: TextAlign.center,
                    style: GoogleFonts.spaceMono(
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
                      color: AppColors.border,
                      height: 1.5,
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXXL),

            // Bouton "J'ai note mon code"
            NeoButton(
              label: 'J\'ai note mon code',
              color: AppColors.success,
              fullWidth: true,
              onPressed: _handleCodeConfirmed,
            ),

            const SizedBox(height: NeoBrutalTheme.paddingL),

            // Texte d'aide
            Text(
              'Vous serez redirige vers la connexion',
              style: GoogleFonts.spaceMono(
                fontSize: 12,
                color: AppColors.border.withValues(alpha: 0.6),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
